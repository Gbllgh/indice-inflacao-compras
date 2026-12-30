"""
05_media_mediana.py
Refaz o índice de preços com a mediana no lugar do PMP (preço médio ponderado),
com os mesmos produtos e os mesmos pesos. Serve de gabarito para a página
"Média x Mediana" do relatório.

Saída (dados/tratados/gabarito/):
  media_mediana_anual.csv, media_mediana_por_grupo.csv, media_mediana_por_categoria.csv

Uso (a partir da raiz do projeto, depois do 02_transformar.py):
  python scripts/05_media_mediana.py
"""
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
TRATADOS = RAIZ / "dados" / "tratados"
GABARITO = TRATADOS / "gabarito"

ANO_BASE, ANO = 2022, 2026


def ler(nome: str) -> pd.DataFrame:
    return pd.read_csv(TRATADOS / nome, sep=";", decimal=",", encoding="utf-8-sig", dtype={"sku": str})


def salvar(df: pd.DataFrame, nome: str) -> None:
    df.to_csv(GABARITO / nome, sep=";", decimal=",", index=False, encoding="utf-8-sig")


def indices(compras: pd.DataFrame) -> pd.DataFrame:
    """Índice de Laspeyres (ano-base = 100) pelo PMP e pela mediana, por ano."""
    g = compras.groupby(["sku", "ano"])
    soma = g[["valor_total", "quantidade"]].sum()
    precos = {"indice_media": (soma.valor_total / soma.quantidade).unstack(),
              "indice_mediana": g.preco_unitario.median().unstack()}
    gasto = soma.valor_total.unstack()[ANO_BASE]
    saida = {}
    for nome, preco in precos.items():
        razao = preco.div(preco[ANO_BASE], axis=0)
        pesos = razao.notna().mul(gasto, axis=0)
        saida[nome] = razao.mul(gasto, axis=0).sum() / pesos.sum() * 100
    return pd.DataFrame(saida)


def main() -> None:
    compras = ler("fato_compras.csv").merge(
        ler("dim_produto.csv")[["sku", "grupo_produto", "categoria"]], on="sku")
    compras["ano"] = pd.to_datetime(compras.data_compra).dt.year

    ipca = ler("dim_ipca.csv")
    ipca = ipca.groupby(pd.to_datetime(ipca.mes).dt.year).ipca_numero_indice.mean()
    anual = indices(compras).assign(ipca=ipca / ipca[ANO_BASE] * 100)
    anual = anual.round(4).rename_axis("ano").reset_index()
    salvar(anual, "media_mediana_anual.csv")
    print(f"Índice da cesta ({ANO_BASE} = 100)\n{anual.round(1).to_string(index=False)}\n")

    for coluna, arquivo in [("grupo_produto", "media_mediana_por_grupo.csv"),
                            ("categoria", "media_mediana_por_categoria.csv")]:
        linhas = [{coluna: nome, **(indices(d).loc[ANO] - 100)} for nome, d in compras.groupby(coluna)]
        tabela = (pd.DataFrame(linhas)
                  .rename(columns={"indice_media": "variacao_media_pct", "indice_mediana": "variacao_mediana_pct"})
                  .sort_values("variacao_media_pct", ascending=False).round(1))
        salvar(tabela, arquivo)
        print(f"Variação de {ANO_BASE} a {ANO} (%)\n{tabela.to_string(index=False)}\n")


if __name__ == "__main__":
    main()
