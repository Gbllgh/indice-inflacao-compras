-- =====================================================================
-- 03_limpeza.sql
-- Define os produtos (SKUs) comparáveis e remove registros inválidos
-- e preços fora da curva. Cada exclusão fica registrada em log_limpeza.
-- =====================================================================

-- 1) Regras básicas de validade
CREATE OR REPLACE TABLE int_precos_validos AS
SELECT *
FROM int_precos_convertidos
WHERE fator_base IS NOT NULL
  AND quantidade     > 0
  AND preco_unitario > 0
  AND data_compra BETWEEN DATE '2022-01-01' AND DATE '2026-11-30';

-- 2) SKU = item do catálogo (CATMAT) + tamanho de embalagem.
--    Assim como no ERP, "café 500 g" e "café 1 kg" são produtos diferentes:
--    comparar o preço de embalagens distintas distorceria o índice.
--    Critérios: os 2 itens CATMAT mais comprados de cada grupo, as 2
--    embalagens mais comuns de cada item, com histórico suficiente.
CREATE OR REPLACE TABLE ref_sku AS
WITH itens AS (
    SELECT codigo_pdm, codigo_catmat, COUNT(*) AS n,
           ROW_NUMBER() OVER (PARTITION BY codigo_pdm ORDER BY COUNT(*) DESC) AS rk_item
    FROM int_precos_validos
    GROUP BY codigo_pdm, codigo_catmat
),
embalagens AS (
    SELECT v.codigo_pdm, v.codigo_catmat, v.fator_base, v.unidade_base,
           COUNT(*)                                              AS n_registros,
           COUNT(DISTINCT DATE_TRUNC('month', v.data_compra))    AS n_meses,
           ROW_NUMBER() OVER (PARTITION BY v.codigo_catmat
                              ORDER BY COUNT(*) DESC)            AS rk_emb
    FROM int_precos_validos v
    JOIN itens i USING (codigo_pdm, codigo_catmat)
    WHERE i.rk_item <= 2
    GROUP BY v.codigo_pdm, v.codigo_catmat, v.fator_base, v.unidade_base
)
SELECT
    codigo_catmat || '-' || REGEXP_REPLACE(CAST(fator_base AS VARCHAR), '\.0$', '') AS sku,
    codigo_pdm, codigo_catmat, fator_base, unidade_base,
    n_registros, n_meses
FROM embalagens
WHERE rk_emb <= 2
  AND n_registros >= 100
  AND n_meses     >= 40    -- presente em pelo menos 40 dos 59 meses
  -- Toalha de papel: só pacotes de folhas (pacotes de "2 UN" são rolos)
  AND NOT (codigo_pdm = 12792 AND fator_base < 100);

CREATE OR REPLACE TABLE int_precos_sku AS
SELECT s.sku, v.*
FROM int_precos_validos v
JOIN ref_sku s USING (codigo_catmat, fator_base);

-- 3) Preços fora da curva: erros de digitação e unidades trocadas
--    (ex.: preço do fardo lançado como preço do rolo).
--    Regra: manter preços entre 40% e 250% da mediana do SKU no mesmo ano.
CREATE OR REPLACE TABLE int_precos_preco_ok AS
WITH med AS (
    SELECT sku, YEAR(data_compra) AS ano, MEDIAN(preco_unitario) AS mediana
    FROM int_precos_sku
    GROUP BY sku, YEAR(data_compra)
)
SELECT p.*
FROM int_precos_sku p
JOIN med m ON m.sku = p.sku AND m.ano = YEAR(p.data_compra)
WHERE p.preco_unitario BETWEEN 0.4 * m.mediana AND 2.5 * m.mediana;

-- 4) Quantidades atípicas: atas de registro de preço podem trazer volumes
--    gigantes (ex.: 19 milhões de litros de água) que dominariam o preço
--    médio ponderado. Removemos o 1% de maior quantidade de cada SKU.
CREATE OR REPLACE TABLE int_precos_limpos AS
WITH p99 AS (
    SELECT sku, QUANTILE_CONT(quantidade, 0.99) AS limite
    FROM int_precos_preco_ok
    GROUP BY sku
)
SELECT p.*
FROM int_precos_preco_ok p
JOIN p99 USING (sku)
WHERE p.quantidade <= p99.limite;

-- 5) Log: quantos registros saíram em cada etapa
CREATE OR REPLACE TABLE log_limpeza AS
SELECT 1 AS etapa, 'Registros brutos da API'                       AS descricao, (SELECT COUNT(*) FROM stg_precos)             AS registros UNION ALL
SELECT 2, 'Após remover duplicados',                                        (SELECT COUNT(*) FROM stg_precos_dedup)        UNION ALL
SELECT 3, 'Após remover unidades ambíguas e valores inválidos',             (SELECT COUNT(*) FROM int_precos_validos)      UNION ALL
SELECT 4, 'Após restringir aos SKUs comparáveis',                           (SELECT COUNT(*) FROM int_precos_sku)          UNION ALL
SELECT 5, 'Após remover preços fora da curva',                              (SELECT COUNT(*) FROM int_precos_preco_ok)     UNION ALL
SELECT 6, 'Após remover quantidades atípicas (base final)',                 (SELECT COUNT(*) FROM int_precos_limpos)
ORDER BY etapa;
