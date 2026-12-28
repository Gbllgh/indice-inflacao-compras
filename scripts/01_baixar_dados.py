"""
01_baixar_dados.py
Baixa os dados brutos usados no projeto:
  * Preços praticados em compras públicas (API de Dados Abertos
    do Compras.gov.br), para os grupos de produto (PDM) da cesta
  * IPCA - número-índice mensal (API SIDRA do IBGE, tabela 1737)

Saída:
  dados/brutos/precos_praticados.csv.gz
  dados/brutos/ipca_numero_indice.csv

Uso (a partir da raiz do projeto):
  python scripts/01_baixar_dados.py
"""
import csv
import gzip
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
BRUTOS = RAIZ / "dados" / "brutos"
CESTA = RAIZ / "dados" / "referencia" / "cesta_pdm.csv"

API_PRECOS = "https://dadosabertos.compras.gov.br/modulo-pesquisa-preco/1_consultarMaterial"
API_IPCA = "https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2266/p/202112-202612"
DATA_INICIO, DATA_FIM = "2022-01-01", "2026-11-30"

COLUNAS = [
    "idCompraItem", "idCompra", "dataCompra", "dataHoraAtualizacaoItem",
    "codigoPdm", "nomePdm", "codigoItemCatalogo", "descricaoItem",
    "siglaUnidadeFornecimento", "nomeUnidadeFornecimento",
    "capacidadeUnidadeFornecimento", "siglaUnidadeMedida",
    "quantidade", "precoUnitario", "niFornecedor", "nomeFornecedor", "marca",
    "codigoUasg", "nomeUasg", "codigoOrgao", "nomeOrgao", "estado",
    "municipio", "esfera", "poder", "modalidade", "forma",
]


def get_json(url: str, tentativas: int = 6):
    """GET com novas tentativas: a API pública às vezes demora ou falha."""
    for t in range(tentativas):
        try:
            with urllib.request.urlopen(url, timeout=240) as resp:
                return json.load(resp)
        except Exception as erro:  # noqa: BLE001
            espera = 5 * (t + 1)
            print(f"  falha ({erro}); nova tentativa em {espera}s")
            time.sleep(espera)
    raise RuntimeError(f"Não foi possível baixar: {url}")


def baixar_pdm(codigo_pdm: str) -> list[dict]:
    """Baixa todas as páginas de um grupo de produto (PDM)."""
    registros, pagina = [], 1
    while True:
        url = (f"{API_PRECOS}?pagina={pagina}&tamanhoPagina=500"
               f"&tipo=codigoPdm&codigo={codigo_pdm}"
               f"&dataCompraInicio={DATA_INICIO}&dataCompraFim={DATA_FIM}")
        dados = get_json(url)
        registros += dados.get("resultado", [])
        print(f"PDM {codigo_pdm}: página {pagina} "
              f"(faltam {dados.get('paginasRestantes', 0)})")
        if dados.get("paginasRestantes", 0) <= 0:
            return registros
        pagina += 1


def main() -> None:
    BRUTOS.mkdir(parents=True, exist_ok=True)

    with open(CESTA, encoding="utf-8") as f:
        pdms = [linha["codigo_pdm"] for linha in csv.DictReader(f)]

    # 4 downloads em paralelo para não sobrecarregar a API pública
    with ThreadPoolExecutor(max_workers=4) as executor:
        resultados = list(executor.map(baixar_pdm, pdms))

    destino = BRUTOS / "precos_praticados.csv.gz"
    total = 0
    with gzip.open(destino, "wt", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=COLUNAS, extrasaction="ignore")
        escritor.writeheader()
        for registros in resultados:
            escritor.writerows(registros)
            total += len(registros)
    print(f"{total} registros salvos em {destino}")

    ipca = get_json(API_IPCA)[1:]  # a primeira linha é o cabeçalho
    with open(BRUTOS / "ipca_numero_indice.csv", "w", encoding="utf-8", newline="") as f:
        escritor = csv.writer(f)
        escritor.writerow(["ano_mes", "ipca_numero_indice"])
        for linha in ipca:
            if linha["V"] not in ("...", "-"):
                escritor.writerow([linha["D3C"], linha["V"]])
    print(f"IPCA: {len(ipca)} meses salvos")


if __name__ == "__main__":
    main()
