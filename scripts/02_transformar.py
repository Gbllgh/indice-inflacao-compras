"""
02_transformar.py
Executa os scripts SQL da pasta sql/ (em ordem) no DuckDB e exporta as
tabelas do modelo para dados/tratados/, prontas para o Power BI.

Os CSVs saem no padrão brasileiro (separador ";" e decimal ","), para que o
Power BI em português leia os números corretamente sem ajustes.

Uso (a partir da raiz do projeto):
  pip install duckdb
  python scripts/02_transformar.py
"""
import os
from pathlib import Path

import duckdb

RAIZ = Path(__file__).resolve().parents[1]
SQL = RAIZ / "sql"
TRATADOS = RAIZ / "dados" / "tratados"
GABARITO = TRATADOS / "gabarito"

TABELAS_MODELO = ["fato_compras", "dim_produto", "dim_fornecedor", "dim_orgao", "dim_ipca"]
TABELAS_GABARITO = [
    "log_limpeza", "ref_sku", "ref_indice_trimestral", "ref_indice_anual",
    "ref_ipca_trimestral", "ref_efeito_preco_produto_2026",
]


def exportar(con: duckdb.DuckDBPyConnection, tabela: str, pasta: Path, casas: int | None = None,
             ordenar: bool = False) -> None:
    # ordem fixa das linhas: sem isso, o DuckDB pode mudar a ordem a cada execução
    ordem = " ORDER BY ALL" if ordenar else ""
    df = con.execute(f"FROM {tabela}{ordem}").df()
    if casas is not None:
        df = df.round(casas)
    # utf-8-sig: o Power BI e o Excel reconhecem os acentos automaticamente
    df.to_csv(pasta / f"{tabela}.csv", sep=";", decimal=",", index=False,
              encoding="utf-8-sig", date_format="%Y-%m-%d")
    print(f"  {tabela}: {len(df)} linhas")


def main() -> None:
    os.chdir(RAIZ)  # os SQLs usam caminhos relativos à raiz do projeto
    TRATADOS.mkdir(parents=True, exist_ok=True)
    GABARITO.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect()
    for arquivo in sorted(SQL.glob("*.sql")):
        print(f"Executando {arquivo.name}")
        con.execute(arquivo.read_text(encoding="utf-8"))

    print("\nResumo da limpeza:")
    for etapa, descricao, registros in con.execute("FROM log_limpeza").fetchall():
        print(f"  {etapa}. {descricao}: {registros:,}".replace(",", "."))

    print("\nExportando modelo:")
    for tabela in TABELAS_MODELO:
        exportar(con, tabela, TRATADOS, ordenar=True)

    print("\nExportando gabarito (números de controle):")
    for tabela in TABELAS_GABARITO:
        exportar(con, tabela, GABARITO, casas=4, ordenar=tabela == "ref_sku")


if __name__ == "__main__":
    main()
