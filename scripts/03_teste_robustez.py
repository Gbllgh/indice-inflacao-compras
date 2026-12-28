"""
03_teste_robustez.py
Teste de robustez: as conclusões do dashboard continuam valendo quando as
regras de limpeza mudam?

O script refaz o índice e o efeito preço com outras regras de limpeza e estima
a margem de incerteza por reamostragem (bootstrap) das unidades compradoras.
Uma conclusão só é tratada como firme se resistir às duas coisas.

Saída (em dados/tratados/gabarito/):
  teste_robustez_cenarios.csv   resultados por regra de limpeza
  teste_robustez_intervalos.csv intervalo de 95% por período

Uso (a partir da raiz do projeto):
  python scripts/03_teste_robustez.py
"""
import os
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
GABARITO = RAIZ / "dados" / "tratados" / "gabarito"
ANO_BASE = 2022
ANOS = [2023, 2024, 2025, 2026]
REAMOSTRAS = 500

# nome, piso e teto do preço (em relação à mediana anual do produto),
# quantil máximo de quantidade
CENARIOS = [
    ("Regra do projeto (40% a 250%, sem o 1% maior)", 0.40, 2.5, 0.99),
    ("Faixa de preço mais estreita (50% a 200%)", 0.50, 2.0, 0.99),
    ("Faixa de preço mais larga (25% a 400%)", 0.25, 4.0, 0.99),
    ("Sem o corte de quantidade", 0.40, 2.5, 1.00),
    ("Corte de quantidade maior (sem os 5% maiores)", 0.40, 2.5, 0.95),
    ("Sem nenhum corte", 0.00, float("inf"), 1.00),
]


def carregar() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compras dos produtos da cesta antes dos cortes, e o IPCA mensal."""
    os.chdir(RAIZ)  # os SQLs usam caminhos relativos à raiz do projeto
    con = duckdb.connect()
    for nome in ["01_staging", "02_conversao_unidades", "03_limpeza"]:
        con.execute((RAIZ / "sql" / f"{nome}.sql").read_text(encoding="utf-8"))
    compras = con.execute("""
        SELECT sku, codigo_uasg, quantidade, preco_unitario,
               ROUND(quantidade * preco_unitario, 2) AS valor,
               YEAR(data_compra) AS ano, QUARTER(data_compra) AS trimestre
        FROM int_precos_sku
        ORDER BY id_compra_item
    """).df()
    ipca = con.execute("""
        SELECT ano_mes // 100 AS ano, ano_mes % 100 AS mes, ipca_numero_indice AS valor
        FROM read_csv('dados/brutos/ipca_numero_indice.csv', header = true)
    """).df()
    return compras, ipca


def limpar(df: pd.DataFrame, piso: float, teto: float, quantil: float) -> pd.DataFrame:
    mediana = df.groupby(["sku", "ano"])["preco_unitario"].transform("median")
    df = df[(df["preco_unitario"] >= piso * mediana) & (df["preco_unitario"] <= teto * mediana)]
    if quantil < 1:
        limite = df.groupby("sku")["quantidade"].transform(lambda q: q.quantile(quantil))
        df = df[df["quantidade"] <= limite]
    return df


def pmp(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("sku")[["valor", "quantidade"]].sum()
    return g.assign(pmp=g["valor"] / g["quantidade"])


def indice(base: pd.DataFrame, periodo: pd.DataFrame) -> float:
    """Laspeyres de base fixa, igual à medida DAX Indice de Preco."""
    b, p = pmp(base), pmp(periodo)
    skus = b.index.intersection(p.index)
    peso = b.loc[skus, "valor"]
    return 100 * (peso * p.loc[skus, "pmp"] / b.loc[skus, "pmp"]).sum() / peso.sum()


def efeito_preco(anterior: pd.DataFrame, atual: pd.DataFrame) -> tuple[float, float]:
    a, b = pmp(atual), pmp(anterior)
    skus = a.index.intersection(b.index)
    q = a.loc[skus, "quantidade"]
    efeito = ((a.loc[skus, "pmp"] - b.loc[skus, "pmp"]) * q).sum()
    return efeito, 100 * efeito / (b.loc[skus, "pmp"] * q).sum()


def indicadores(df: pd.DataFrame) -> dict:
    por_ano = dict(tuple(df.groupby("ano")))
    base, ultimo = por_ano[ANO_BASE], por_ano[ANOS[-1]]
    r = {f"indice_{a}": indice(base, por_ano[a]) for a in ANOS}
    r["indice_2026_T4"] = indice(base, ultimo[ultimo["trimestre"] == 4])
    r["efeito_preco_2026"], r["variacao_2026_pct"] = efeito_preco(por_ano[ANOS[-2]], ultimo)
    return r


def ipca_referencia(ipca: pd.DataFrame) -> dict:
    base = ipca.loc[ipca["ano"] == ANO_BASE, "valor"].mean()
    r = {f"indice_{a}": 100 * ipca.loc[ipca["ano"] == a, "valor"].mean() / base for a in ANOS}
    t4 = ipca[(ipca["ano"] == ANOS[-1]) & (ipca["mes"] >= 10)]
    r["indice_2026_T4"] = 100 * t4["valor"].mean() / base
    return r


def reamostrar(df: pd.DataFrame) -> pd.DataFrame:
    """Sorteia unidades compradoras com reposição e recalcula os indicadores."""
    rng = np.random.default_rng(42)
    df = df.reset_index(drop=True)
    linhas = list(df.groupby("codigo_uasg").indices.values())
    amostras = []
    for _ in range(REAMOSTRAS):
        sorteio = rng.integers(0, len(linhas), len(linhas))
        amostras.append(indicadores(df.iloc[np.concatenate([linhas[i] for i in sorteio])]))
    return pd.DataFrame(amostras)


def salvar(df: pd.DataFrame, nome: str) -> None:
    GABARITO.mkdir(parents=True, exist_ok=True)
    df.round(2).to_csv(GABARITO / nome, sep=";", decimal=",", index=False, encoding="utf-8-sig")


def main() -> None:
    compras, ipca = carregar()
    ref = ipca_referencia(ipca)

    linhas = [{"cenario": "IPCA (referência)", **ref}]
    for nome, piso, teto, quantil in CENARIOS:
        df = limpar(compras, piso, teto, quantil)
        linhas.append({"cenario": nome, "compras": len(df), **indicadores(df)})
    cenarios = pd.DataFrame(linhas).astype({"compras": "Int64"})
    salvar(cenarios, "teste_robustez_cenarios.csv")
    print("Resultado por regra de limpeza (2022 = 100)")
    print(cenarios.round(1).to_string(index=False))

    base = limpar(compras, *CENARIOS[0][1:])
    amostras = reamostrar(base)
    pontual = indicadores(base)
    intervalos = pd.DataFrame([
        {
            "indicador": c,
            "valor": pontual[c],
            "minimo_95": amostras[c].quantile(0.025),
            "maximo_95": amostras[c].quantile(0.975),
            "ipca": ref.get(c),
            "pct_reamostras_abaixo_ipca": 100 * (amostras[c] < ref[c]).mean() if c in ref else None,
        }
        for c in amostras.columns
    ])
    salvar(intervalos, "teste_robustez_intervalos.csv")
    print(f"\nIntervalo de 95% ({REAMOSTRAS} reamostras de unidades compradoras)")
    print(intervalos.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
