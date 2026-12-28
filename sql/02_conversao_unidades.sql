-- =====================================================================
-- 02_conversao_unidades.sql
-- Padroniza as unidades de fornecimento.
--
-- Problema: o mesmo produto aparece com codificações diferentes
-- (ex.: água sanitária comprada como "FR 1 L", "GRF 1 L", "L" ou
-- "FR 1000 ML"). Sem padronizar, não dá para comparar preços.
--
-- Solução: cada linha recebe
--   * unidade_base : família de medida do grupo (KG, L ou UN)
--   * fator_base   : quanto da unidade base existe em 1 unidade de
--                    fornecimento (ex.: "PCT 500 G" -> 0,5 KG)
-- Combinações ambíguas (ex.: "CX 24 UN" de detergente, sem o volume de
-- cada frasco) ficam com fator NULL e são descartadas na limpeza.
-- =====================================================================

-- 1) Unidade base de cada grupo de produto (PDM)
CREATE OR REPLACE TABLE ref_unidade_base AS
SELECT * FROM (VALUES
    (19766, 'KG'),  -- Café
    (19777, 'KG'),  -- Açúcar
    (1157,  'KG'),  -- Eletrodo de solda
    (19555, 'L'),   -- Água mineral
    (2166,  'L'),   -- Água sanitária
    (715,   'L'),   -- Álcool etílico
    (6136,  'L'),   -- Detergente
    (5849,  'UN'),  -- Copo descartável
    (10383, 'UN'),  -- Papel higiênico (rolo)
    (12792, 'UN'),  -- Toalha de papel (folha)
    (11903, 'UN'),  -- Saco de lixo
    (99,    'UN'),  -- Caneta esferográfica
    (419,   'UN'),  -- Luva de proteção
    (19095, 'UN'),  -- Lâmpada LED
    (567,   'UN'),  -- Disco de corte
    (7592,  'UN')   -- Fita isolante (rolo)
) AS t(codigo_pdm, unidade_base);

-- 2) Tabela de conversão: unidade de medida -> família e multiplicador
CREATE OR REPLACE TABLE ref_conversao_medida AS
SELECT * FROM (VALUES
    ('G',  'KG', 0.001),
    ('KG', 'KG', 1.0),
    ('ML', 'L',  0.001),
    ('L',  'L',  1.0),
    ('UN', 'UN', 1.0),
    ('FL', 'UN', 1.0),   -- folhas (toalha de papel)
    ('RO', 'UN', 1.0)    -- rolos (papel higiênico)
) AS t(unid_medida, familia, multiplicador);

-- 3) Aplica a conversão
CREATE OR REPLACE TABLE int_precos_convertidos AS
SELECT
    s.*,
    b.unidade_base,
    CASE
        -- Fita isolante: rolo de 20 m informado em metros equivale a 1 rolo
        WHEN s.codigo_pdm = 7592 AND s.unid_fornecimento = 'RO'
             AND s.unid_medida = 'M' AND s.capacidade = 20       THEN 1.0
        -- Toalha de papel: a base é a folha; pacotes em rolos não são comparáveis
        WHEN s.codigo_pdm = 12792 AND s.unid_medida = 'RO'        THEN NULL
        -- Caso geral: capacidade x multiplicador, se a família bate com a base
        WHEN s.capacidade > 0 AND c.familia = b.unidade_base      THEN s.capacidade * c.multiplicador
        -- Produtos vendidos em pacote: "UN" sem capacidade é ambíguo
        -- (pode ser 1 rolo ou 1 pacote inteiro), então é descartado
        WHEN s.codigo_pdm IN (10383, 12792, 11903, 5849, 419)
             AND COALESCE(s.capacidade, 0) = 0                    THEN NULL
        -- Sem capacidade: só vale se a própria unidade de fornecimento for a base
        WHEN COALESCE(s.capacidade, 0) = 0 AND s.unid_medida IS NULL
             AND s.unid_fornecimento = b.unidade_base             THEN 1.0
        ELSE NULL                                                  -- ambíguo
    END AS fator_base
FROM stg_precos_dedup s
JOIN ref_unidade_base b       ON b.codigo_pdm = s.codigo_pdm
LEFT JOIN ref_conversao_medida c ON c.unid_medida = s.unid_medida;
