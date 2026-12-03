CREATE TABLE dim_colecao AS
SELECT group_id, nome, sigla, data_lancamento, responsavel,
       CASE WHEN nome ILIKE 'ME%' OR sigla IN ('MEG', 'PFL', 'ASC', 'POR', 'CRI', 'PBL', '30C')
            THEN 'Mega Evolution' ELSE 'Scarlet & Violet' END AS serie
FROM colecao
QUALIFY row_number() OVER (PARTITION BY group_id ORDER BY arquivo) = 1;

CREATE TABLE dim_produto AS
SELECT product_id, group_id, nome, tipo_produto, raridade, numero, image_url, url,
       CASE WHEN tipo_produto <> 'selado' THEN NULL
            WHEN nome ILIKE '%case%' THEN 'Case'
            WHEN nome ILIKE '%booster box%' THEN 'Booster Box'
            WHEN nome ILIKE '%elite trainer box%' THEN 'Elite Trainer Box'
            WHEN nome ILIKE '%booster bundle%' THEN 'Booster Bundle'
            WHEN nome ILIKE '%blister%' THEN 'Blister'
            WHEN nome ILIKE '%booster pack%' THEN 'Booster Pack'
            ELSE 'Outros' END AS categoria_selado
FROM produto
WHERE tipo_produto IN ('carta', 'selado')
QUALIFY row_number() OVER (PARTITION BY group_id, product_id ORDER BY arquivo) = 1;

CREATE TABLE dim_acabamento AS
SELECT DISTINCT acabamento
FROM preco_diario
WHERE acabamento IS NOT NULL;

CREATE TABLE dim_data AS
WITH limites AS (SELECT min(data) AS inicio, max(data) AS fim FROM preco_diario)
SELECT dia::DATE AS data, isodow(dia)::INTEGER AS dia_semana,
       week(dia)::INTEGER AS semana, month(dia)::INTEGER AS mes, year(dia)::INTEGER AS ano
FROM limites, unnest(generate_series(inicio, fim, INTERVAL 1 DAY)) AS d(dia);

CREATE TABLE fato_cambio_diario AS
WITH fechamento AS (
    SELECT * FROM cambio_diario
    WHERE boletim = 'Fechamento' AND cotacao_venda > 0 AND cotacao_compra > 0
    QUALIFY row_number() OVER (
        PARTITION BY data
        ORDER BY CASE WHEN arquivo LIKE 's3://%' THEN 1 ELSE 0 END,
                 data_hora_cotacao DESC NULLS LAST, arquivo
    ) = 1
), cdi AS (
    SELECT * FROM cdi_diario
    WHERE taxa_dia >= 0 AND isfinite(taxa_dia)
    QUALIFY row_number() OVER (
        PARTITION BY data
        ORDER BY CASE WHEN arquivo LIKE 's3://%' THEN 1 ELSE 0 END, arquivo
    ) = 1
)
SELECT d.data, c.data AS data_ptax, c.cotacao_compra, c.cotacao_venda,
       coalesce(i.taxa_dia, 0.0) AS taxa_dia, i.data IS NOT NULL AS cdi_publicado,
       c.chave_raw AS chave_raw_ptax, i.chave_raw AS chave_raw_cdi
FROM dim_data d
ASOF LEFT JOIN fechamento c ON d.data >= c.data
LEFT JOIN cdi i ON i.data = d.data;

CREATE TABLE fato_preco_diario AS
WITH preco AS (
    SELECT * EXCLUDE (arquivo)
    FROM preco_diario
    WHERE data IS NOT NULL AND acabamento IS NOT NULL AND upper(moeda) = 'USD'
    QUALIFY row_number() OVER (
        PARTITION BY group_id, product_id, acabamento, data ORDER BY arquivo
    ) = 1
)
SELECT p.*, c.cotacao_venda, c.data_ptax, p.market_price * c.cotacao_venda AS market_price_brl
FROM preco p
JOIN dim_produto d USING (group_id, product_id)
JOIN dim_colecao s USING (group_id)
JOIN fato_cambio_diario c USING (data);

CREATE VIEW cotacoes AS
SELECT f.*, p.nome, p.tipo_produto, p.categoria_selado, p.raridade, p.numero,
       p.image_url, p.url, c.sigla, c.nome AS colecao,
       coalesce(lower(p.raridade) = 'code card' OR p.nome ILIKE 'Code Card%', false) AS code_card,
       coalesce(lower(p.raridade) IN (
           'double rare', 'ultra rare', 'illustration rare', 'special illustration rare',
           'hyper rare', 'ace spec rare', 'black white rare', 'mega hyper rare',
           'shiny rare', 'shiny ultra rare'
       ), false) AS rara,
       date_diff('day', c.data_lancamento, f.data) AS dias_desde_lancamento
FROM fato_preco_diario f
JOIN dim_produto p USING (group_id, product_id)
JOIN dim_colecao c USING (group_id);

CREATE VIEW exemplares AS
SELECT * FROM cotacoes
WHERE market_price > 0 AND isfinite(market_price) AND NOT code_card
QUALIFY row_number() OVER (
    PARTITION BY group_id, product_id, data
    ORDER BY CASE lower(acabamento)
                WHEN 'normal' THEN 1 WHEN 'holofoil' THEN 2 WHEN 'reverse holofoil' THEN 3 ELSE 4
             END, acabamento
) = 1;
