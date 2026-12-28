"""
04_comparacao_estados.py
Complementa o relatório com três comparações que não estão nas páginas do Power BI:
  1. Índice só entre compras do mesmo estado (o resultado muda se a origem das
     compras muda de um ano para o outro?)
  2. Variação de preço por grupo de produto, de 2022 a 2026
  3. Preço mediano do galão de água de 20 L por estado, em 2026

O intervalo de 95% vem de 1.000 reamostras das unidades compradoras.

Saída (dados/tratados/gabarito/):
  indice_mesmo_estado.csv, variacao_por_grupo.csv, preco_galao_por_estado.csv

Uso (a partir da raiz do projeto, depois do 02_transformar.py):
  python scripts/04_comparacao_estados.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
TRATADOS = RAIZ / "dados" / "tratados"
GABARITO = TRATADOS / "gabarito"

ANO_BASE, ANO = 2022, 2026
REAMOSTRAS = 1000
MIN_COMPRAS = 15  # estados com menos compras do galão ficam de fora
GALAO = "Água mineral sem gás - embalagem retornável - 20 L"


def ler(nome: str) -> pd.DataFrame:
    return pd.read_csv(TRATADOS / nome, sep=";", decimal=",", encoding="utf-8-sig",
                       dtype={"sku": str, "codigo_uasg": str, "cnpj_fornecedor": str})


def salvar(df: pd.DataFrame, nome: str) -> None:
    df.to_csv(GABARITO / nome, sep=";", decimal=",", index=False, encoding="utf-8-sig")


def variacao(resumo: pd.DataFrame, peso=1) -> float:
    """Índice de Laspeyres (igual ao do relatório) menos 100, por chave comparável."""
    r = resumo.assign(v=resumo.valor_total * peso, q=resumo.quantidade * peso)
    t = r.groupby(["chave", "ano"])[["v", "q"]].sum().unstack()
    razao = (t["v"][ANO] / t["q"][ANO]) / (t["v"][ANO_BASE] / t["q"][ANO_BASE])
    ok = razao.notna() & np.isfinite(razao)
    gasto = t["v"][ANO_BASE]
    return (razao[ok] * gasto[ok]).sum() / gasto[ok].sum() * 100 - 100


def com_intervalo(compras: pd.DataFrame, chave: list[str]) -> dict:
    d = compras[compras.ano.isin([ANO_BASE, ANO])]
    d = d.assign(chave=d[chave].agg("|".join, axis=1))
    resumo = d.groupby(["codigo_uasg", "chave", "ano"])[["valor_total", "quantidade"]].sum().reset_index()
    unidades, posicao = np.unique(resumo.codigo_uasg, return_inverse=True)
    n, sorteio = len(unidades), np.random.default_rng(42)
    amostras = [variacao(resumo, np.bincount(sorteio.integers(0, n, n), minlength=n)[posicao])
                for _ in range(REAMOSTRAS)]
    minimo, maximo = np.percentile(amostras, [2.5, 97.5])
    return {"variacao_pct": round(variacao(resumo), 1), "minimo_95": round(minimo, 1),
            "maximo_95": round(maximo, 1), "compras": len(d)}


def main() -> None:
    compras = (ler("fato_compras.csv")
               .merge(ler("dim_produto.csv")[["sku", "produto", "grupo_produto"]], on="sku")
               .merge(ler("dim_orgao.csv")[["codigo_uasg", "uf"]], on="codigo_uasg"))
    compras["ano"] = pd.to_datetime(compras.data_compra).dt.year

    indice = pd.DataFrame([
        {"comparacao": "Todas as compras (relatório)", **com_intervalo(compras, ["sku"])},
        {"comparacao": "Só compras do mesmo estado", **com_intervalo(compras, ["sku", "uf"])},
    ])
    salvar(indice, "indice_mesmo_estado.csv")

    grupos = pd.DataFrame([
        {"grupo_produto": g, **com_intervalo(d, ["sku"])}
        for g, d in compras.groupby("grupo_produto")
        if {ANO_BASE, ANO} <= set(d.ano)
    ]).sort_values("variacao_pct", ascending=False)
    salvar(grupos, "variacao_por_grupo.csv")

    galao = compras[(compras.produto == GALAO) & (compras.ano == ANO)]
    estados = (galao.groupby("uf")
               .agg(preco_mediano=("preco_unitario", "median"), compras=("sku", "size"),
                    unidades_compradoras=("codigo_uasg", "nunique"))
               .query("compras >= @MIN_COMPRAS").round(2).sort_values("preco_mediano").reset_index())
    salvar(estados, "preco_galao_por_estado.csv")

    pmp = compras.groupby(["sku", "ano"])[["valor_total", "quantidade"]].sum()
    pmp = (pmp.valor_total / pmp.quantidade).unstack()
    par = pmp[[ANO_BASE, ANO]].dropna()

    print(f"Variação de preço de {ANO_BASE} a {ANO} (%)\n{indice.to_string(index=False)}\n")
    print(f"Por grupo de produto (%)\n{grupos.to_string(index=False)}\n")
    print(f"Galão de água de 20 L em {ANO}\n{estados.to_string(index=False)}\n")
    print(f"Produtos mais baratos que em {ANO_BASE}: {(par[ANO] < par[ANO_BASE]).sum()} de {len(par)}")


if __name__ == "__main__":
    main()
