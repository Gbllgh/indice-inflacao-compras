-- =====================================================================
-- 05_indice_referencia.sql
-- Calcula em SQL os mesmos indicadores das medidas DAX.
-- É o "gabarito": os números do Power BI devem bater com estes.
--
-- Metodologia (igual às medidas DAX em dax/medidas.dax):
--   PMP            = Σ valor_total / Σ quantidade           (por SKU e período)
--   PMP Base       = PMP do SKU no ano-base (2022)
--   Peso           = gasto do SKU no ano-base
--   Índice         = Σ peso × (PMP / PMP Base) / Σ peso × 100
--                    (só SKUs com compra no período e no ano-base)
--   Efeito Preço   = Σ (PMP − PMP ano anterior) × quantidade do período
--   Variação 12m   = Efeito Preço / Σ PMP ano anterior × quantidade do período
-- =====================================================================

CREATE OR REPLACE TABLE ref_base_2022 AS
SELECT
    sku,
    SUM(valor_total) / SUM(quantidade) AS pmp_base,
    SUM(valor_total)                   AS gasto_base
FROM fato_compras
WHERE YEAR(data_compra) = 2022
GROUP BY sku;

-- Índice por trimestre (granularidade recomendada para os visuais)
CREATE OR REPLACE TABLE ref_indice_trimestral AS
WITH pmp AS (
    SELECT sku,
           YEAR(data_compra) || ' T' || QUARTER(data_compra) AS ano_trimestre,
           SUM(valor_total) / SUM(quantidade)               AS pmp
    FROM fato_compras
    GROUP BY ALL
)
SELECT
    p.ano_trimestre,
    100 * SUM(b.gasto_base * p.pmp / b.pmp_base) / SUM(b.gasto_base) AS indice_cesta,
    COUNT(*)                                                          AS skus_no_indice
FROM pmp p
JOIN ref_base_2022 b USING (sku)
GROUP BY p.ano_trimestre
ORDER BY p.ano_trimestre;

-- Índice por ano
CREATE OR REPLACE TABLE ref_indice_anual AS
WITH pmp AS (
    SELECT sku, YEAR(data_compra) AS ano,
           SUM(valor_total) / SUM(quantidade) AS pmp,
           SUM(quantidade)                    AS q
    FROM fato_compras
    GROUP BY ALL
)
, indice AS (
    SELECT a.ano,
           100 * SUM(b.gasto_base * a.pmp / b.pmp_base) / SUM(b.gasto_base) AS indice_cesta
    FROM pmp a
    JOIN ref_base_2022 b USING (sku)
    GROUP BY a.ano
),
-- Efeito preço contra o ano anterior (SKUs comprados nos dois anos)
efeito AS (
    SELECT a.ano,
           SUM((a.pmp - ant.pmp) * a.q)                          AS efeito_preco,
           SUM((a.pmp - ant.pmp) * a.q) / SUM(ant.pmp * a.q)     AS variacao_preco_ano
    FROM pmp a
    JOIN pmp ant ON ant.sku = a.sku AND ant.ano = a.ano - 1
    GROUP BY a.ano
)
SELECT i.ano, i.indice_cesta, e.efeito_preco, e.variacao_preco_ano
FROM indice i
LEFT JOIN efeito e USING (ano)
ORDER BY i.ano;

-- IPCA no mesmo formato (média do ano-base 2022 = 100)
CREATE OR REPLACE TABLE ref_ipca_trimestral AS
SELECT
    YEAR(mes) || ' T' || QUARTER(mes) AS ano_trimestre,
    100 * AVG(ipca_numero_indice)
        / (SELECT AVG(ipca_numero_indice) FROM dim_ipca WHERE YEAR(mes) = 2022) AS ipca_indice
FROM dim_ipca
WHERE YEAR(mes) >= 2022
GROUP BY ALL
ORDER BY 1;

-- Efeito preço por produto: 2026 vs 2025 (base para o ranking do dashboard)
CREATE OR REPLACE TABLE ref_efeito_preco_produto_2026 AS
WITH atual AS (
    SELECT sku, SUM(valor_total) / SUM(quantidade) AS pmp, SUM(quantidade) AS q
    FROM fato_compras WHERE YEAR(data_compra) = 2026 GROUP BY sku
),
ant AS (
    SELECT sku, SUM(valor_total) / SUM(quantidade) AS pmp
    FROM fato_compras WHERE YEAR(data_compra) = 2025 GROUP BY sku
)
SELECT
    p.categoria, p.produto,
    ant.pmp                   AS pmp_2025,
    atual.pmp                 AS pmp_2026,
    atual.pmp / ant.pmp - 1   AS variacao_preco,
    (atual.pmp - ant.pmp) * atual.q AS efeito_preco
FROM atual
JOIN ant USING (sku)
JOIN dim_produto p USING (sku)
ORDER BY efeito_preco DESC;
