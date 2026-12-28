-- =====================================================================
-- 01_staging.sql
-- Carrega os dados brutos da API de Preços Praticados (Compras.gov.br)
-- e remove registros duplicados.
-- Motor: DuckDB (executado por scripts/02_transformar.py)
-- =====================================================================

CREATE OR REPLACE TABLE stg_precos AS
SELECT *
FROM read_csv('dados/brutos/precos_praticados.csv.gz', header = true, all_varchar = true);

-- A API pode devolver o mesmo item de compra mais de uma vez
-- (ex.: atualizações posteriores do registro). Mantemos a versão mais recente.
CREATE OR REPLACE TABLE stg_precos_dedup AS
SELECT
    idCompraItem                                   AS id_compra_item,
    idCompra                                       AS id_compra,
    CAST(dataCompra AS DATE)                       AS data_compra,
    CAST(codigoPdm AS INTEGER)                     AS codigo_pdm,
    nomePdm                                        AS nome_pdm,
    CAST(codigoItemCatalogo AS INTEGER)            AS codigo_catmat,
    descricaoItem                                  AS descricao_item,
    UPPER(TRIM(siglaUnidadeFornecimento))          AS unid_fornecimento,
    CAST(capacidadeUnidadeFornecimento AS DOUBLE)  AS capacidade,
    UPPER(TRIM(siglaUnidadeMedida))                AS unid_medida,
    CAST(quantidade AS DOUBLE)                     AS quantidade,
    CAST(precoUnitario AS DOUBLE)                  AS preco_unitario,
    niFornecedor                                   AS cnpj_fornecedor,
    nomeFornecedor                                 AS nome_fornecedor,
    codigoUasg                                     AS codigo_uasg,
    nomeUasg                                       AS nome_uasg,
    nomeOrgao                                      AS nome_orgao,
    estado                                         AS uf,
    municipio                                      AS municipio
FROM stg_precos
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY idCompraItem
    ORDER BY dataHoraAtualizacaoItem DESC
) = 1;
