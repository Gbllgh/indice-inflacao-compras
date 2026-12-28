-- =====================================================================
-- 04_modelo.sql
-- Monta o modelo estrela consumido pelo Power BI:
--   fato_compras  +  dim_produto, dim_fornecedor, dim_orgao, dim_ipca
-- (a tabela Calendário é criada no próprio Power BI, em DAX)
-- =====================================================================

CREATE OR REPLACE TABLE ref_nomes_itens AS
SELECT * FROM read_csv('dados/referencia/nomes_itens.csv', header = true);

CREATE OR REPLACE TABLE ref_cesta AS
SELECT * FROM read_csv('dados/referencia/cesta_pdm.csv', header = true);

-- ---------------------------------------------------------------------
-- dim_produto: um registro por SKU (item CATMAT + embalagem)
-- ---------------------------------------------------------------------
CREATE OR REPLACE TABLE dim_produto AS
WITH base AS (
    SELECT
        s.sku,
        s.codigo_catmat,
        s.codigo_pdm,
        s.fator_base,
        s.unidade_base,
        n.nome_item,
        c.grupo_produto,
        c.categoria,
        CASE
            WHEN s.unidade_base = 'KG' AND s.fator_base < 1 THEN CAST(ROUND(s.fator_base * 1000) AS INTEGER) || ' g'
            WHEN s.unidade_base = 'KG'                      THEN CAST(s.fator_base AS INTEGER) || ' kg'
            WHEN s.unidade_base = 'L'  AND s.fator_base < 1 THEN CAST(ROUND(s.fator_base * 1000) AS INTEGER) || ' ml'
            WHEN s.unidade_base = 'L'                       THEN CAST(s.fator_base AS INTEGER) || ' L'
            WHEN s.fator_base = 1                           THEN 'unidade'
            ELSE 'embalagem c/ ' || CAST(s.fator_base AS INTEGER)
        END AS embalagem
    FROM ref_sku s
    LEFT JOIN ref_nomes_itens n ON n.codigo_catmat = s.codigo_catmat
    LEFT JOIN ref_cesta      c ON c.codigo_pdm    = s.codigo_pdm
)
SELECT
    b.sku,
    b.nome_item || ' - ' || b.embalagem                        AS produto,
    b.nome_item                                                AS item,
    b.embalagem,
    b.grupo_produto,
    b.categoria,
    b.codigo_catmat,
    b.codigo_pdm,
    b.unidade_base,
    b.fator_base,
    (SELECT ANY_VALUE(descricao_item) FROM int_precos_limpos p
      WHERE p.codigo_catmat = b.codigo_catmat)                 AS descricao_catalogo
FROM base b;

-- ---------------------------------------------------------------------
-- Privacidade: parte dos fornecedores é pessoa física ou MEI, com o CPF no
-- identificador ou no próprio nome. O CPF sai mascarado (***.123.456-**),
-- o mesmo padrão do Portal da Transparência. O CNPJ não muda.
-- ---------------------------------------------------------------------
CREATE OR REPLACE MACRO mascarar_cpf(texto) AS
    regexp_replace(
        texto,
        '(^|[^0-9])[0-9]{3}\.?([0-9]{3})\.?([0-9]{3})-?[0-9]{2}($|[^0-9])',
        '\1***.\2.\3-**\4',
        'g'
    );

-- ---------------------------------------------------------------------
-- dim_fornecedor e dim_orgao
-- ---------------------------------------------------------------------
CREATE OR REPLACE TABLE dim_fornecedor AS
SELECT
    mascarar_cpf(cnpj_fornecedor)            AS cnpj_fornecedor,
    mascarar_cpf(ANY_VALUE(nome_fornecedor)) AS fornecedor
FROM int_precos_limpos
GROUP BY cnpj_fornecedor;

CREATE OR REPLACE TABLE dim_orgao AS
SELECT
    codigo_uasg,
    ANY_VALUE(nome_uasg)  AS unidade_compradora,
    ANY_VALUE(nome_orgao) AS orgao,
    ANY_VALUE(uf)         AS uf,
    ANY_VALUE(municipio)  AS municipio
FROM int_precos_limpos
GROUP BY codigo_uasg;

-- ---------------------------------------------------------------------
-- fato_compras: um registro por item de compra
-- ---------------------------------------------------------------------
CREATE OR REPLACE TABLE fato_compras AS
SELECT
    id_compra_item,
    data_compra,
    sku,
    mascarar_cpf(cnpj_fornecedor) AS cnpj_fornecedor,
    codigo_uasg,
    quantidade,
    preco_unitario,
    ROUND(quantidade * preco_unitario, 2) AS valor_total
FROM int_precos_limpos;

-- ---------------------------------------------------------------------
-- dim_ipca: número-índice mensal do IPCA (IBGE, tabela 1737)
-- ---------------------------------------------------------------------
CREATE OR REPLACE TABLE dim_ipca AS
SELECT
    MAKE_DATE(CAST(SUBSTR(CAST(ano_mes AS VARCHAR), 1, 4) AS INTEGER),
              CAST(SUBSTR(CAST(ano_mes AS VARCHAR), 5, 2) AS INTEGER), 1) AS mes,
    ipca_numero_indice
FROM read_csv('dados/brutos/ipca_numero_indice.csv', header = true);
