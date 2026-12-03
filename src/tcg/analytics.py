"""Consultas das cinco perguntas e do placar da turma."""

from tcg.storage import GROUP_ID

PRICE = {"BRL": "market_price_brl", "USD": "market_price"}


def ranking(db):
    return db.execute("""
        WITH janela AS (
            SELECT min(data) AS inicio, max(data) AS fim
            FROM fato_preco_diario WHERE group_id = ?
        ), pares AS (
            SELECT p.product_id, p.nome, p.acabamento, p.image_url, p.url,
                   p.market_price AS usd_inicio, u.market_price AS usd_fim,
                   p.market_price_brl AS brl_inicio, u.market_price_brl AS brl_fim,
                   p.chave_raw AS raw_inicio, u.chave_raw AS raw_fim,
                   u.market_price / p.market_price - 1 AS retorno_usd,
                   u.cotacao_venda / p.cotacao_venda - 1 AS retorno_cambio,
                   u.market_price_brl / p.market_price_brl - 1 AS retorno_brl
            FROM cotacoes p
            JOIN cotacoes u USING (group_id, product_id, acabamento)
            CROSS JOIN janela j
            WHERE p.group_id = ? AND p.data = j.inicio AND u.data = j.fim AND j.fim > j.inicio
              AND p.tipo_produto = 'carta' AND NOT p.code_card
              AND p.market_price > 1 AND u.market_price > 0
              AND isfinite(p.market_price) AND isfinite(u.market_price)
        )
        SELECT *, retorno_usd * retorno_cambio AS efeito_cruzado FROM pares
    """, [GROUP_ID, GROUP_ID]).df()


def sealed_vs_cards(db, currency):
    price = PRICE[currency]
    return db.execute(f"""
        WITH janela AS (
            SELECT min(data) AS inicio, max(data) AS fim
            FROM fato_preco_diario WHERE group_id = ?
        ), totais AS (
            SELECT data, avg({price}) FILTER (WHERE tipo_produto = 'selado') AS selados,
                   sum({price}) FILTER (WHERE tipo_produto = 'carta' AND rara) AS raras
            FROM exemplares WHERE group_id = ? GROUP BY data
        )
        SELECT d.data, 100 * t.selados / nullif(b.selados, 0) AS "Selados",
               100 * t.raras / nullif(b.raras, 0) AS "Double Rare e superiores"
        FROM dim_data d CROSS JOIN janela j
        LEFT JOIN totais t USING (data)
        LEFT JOIN totais b ON b.data = j.inicio
        WHERE d.data BETWEEN j.inicio AND j.fim ORDER BY d.data
    """, [GROUP_ID, GROUP_ID]).df()


def coverage(db):
    return db.execute("""
        SELECT group_id, sigla, min(data) AS inicio, max(data) AS fim,
               count(DISTINCT data) AS observacoes
        FROM exemplares WHERE tipo_produto = 'carta' GROUP BY ALL ORDER BY sigla
    """).df()


def class_indices(db, currency, groups):
    price = PRICE[currency]
    return db.execute(f"""
        WITH totais AS (
            SELECT group_id, sigla, data, sum({price}) AS valor
            FROM exemplares
            WHERE tipo_produto = 'carta' AND group_id = ANY(?) AND {price} > 0
            GROUP BY ALL
        ), dias_comuns AS (
            SELECT data FROM totais GROUP BY data HAVING count(*) = ?
        ), janela AS (
            SELECT min(data) AS inicio, max(data) AS fim FROM dias_comuns
        ), bases AS (
            SELECT t.* FROM totais t, janela j WHERE t.data = j.inicio
        ), dias AS (
            SELECT d.data, j.inicio FROM dim_data d, janela j WHERE d.data BETWEEN j.inicio AND j.fim
        )
        SELECT d.data, b.sigla AS serie, 100 * t.valor / b.valor AS indice
        FROM dias d CROSS JOIN bases b
        LEFT JOIN totais t ON t.group_id = b.group_id AND t.data = d.data
        UNION ALL
        SELECT d.data, 'PTAX' AS serie, 100 * f.cotacao_venda / nullif(b.cotacao_venda, 0) AS indice
        FROM dias d JOIN fato_cambio_diario f ON f.data = d.data
        JOIN fato_cambio_diario b ON b.data = d.inicio
        ORDER BY data, serie
    """, [list(groups), len(groups)]).df()


def concentration(db, currency, groups):
    price = PRICE[currency]
    cards = db.execute(f"""
        WITH ultima AS (
            SELECT group_id, max(data) AS data
            FROM fato_preco_diario WHERE group_id = ANY(?) GROUP BY group_id
        )
        SELECT e.data, e.group_id, e.sigla, e.product_id, e.nome, e.acabamento,
               e.image_url, e.url, e.chave_raw, coalesce(e.raridade, 'Sem raridade') AS raridade,
               e.{price} AS valor,
               sum(e.{price}) OVER (PARTITION BY e.group_id) AS total,
               sum(e.{price}) OVER (
                   PARTITION BY e.group_id ORDER BY e.{price} DESC, e.product_id
                   ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
               ) AS acumulado
        FROM exemplares e JOIN ultima u USING (group_id, data)
        WHERE e.tipo_produto = 'carta' AND e.{price} > 0
        ORDER BY e.sigla, valor DESC, e.product_id
    """, [list(groups)]).df()
    shares = cards.groupby(["sigla", "raridade"], as_index=False).agg(
        valor=("valor", "sum"), total=("total", "first")
    )
    shares["participacao"] = shares["valor"] / shares["total"]
    threshold = cards[(cards["acumulado"] - cards["valor"]) < 0.8 * cards["total"]]
    return shares, threshold


def risk_return(db, currency, start, end):
    price = PRICE[currency]
    return db.execute(f"""
        WITH diarios AS (
            SELECT *, {price} AS valor,
                   lag({price}) OVER w AS anterior, lag(data) OVER w AS data_anterior
            FROM cotacoes
            WHERE data BETWEEN ? AND ? AND tipo_produto = 'carta' AND NOT code_card
              AND {price} > 0 AND market_price > 0 AND isfinite(market_price)
            WINDOW w AS (PARTITION BY group_id, product_id, acabamento ORDER BY data)
        ), resultado AS (
            SELECT group_id, product_id, acabamento, any_value(nome) AS nome,
                   any_value(sigla) AS sigla, any_value(image_url) AS image_url, any_value(url) AS url,
                   min(data) AS inicio, max(data) AS fim,
                   first(chave_raw ORDER BY data) AS raw_inicio,
                   last(chave_raw ORDER BY data) AS raw_fim,
                   last(valor ORDER BY data) / first(valor ORDER BY data) - 1 AS retorno,
                   stddev_samp(valor / anterior - 1)
                       FILTER (WHERE date_diff('day', data_anterior, data) = 1) AS volatilidade,
                   count(*) FILTER (WHERE date_diff('day', data_anterior, data) = 1) AS n_retornos
            FROM diarios GROUP BY group_id, product_id, acabamento
            HAVING first(market_price ORDER BY data) > 5 AND n_retornos >= 2
        )
        SELECT * FROM resultado
        QUALIFY row_number() OVER (
            PARTITION BY group_id, product_id
            ORDER BY CASE lower(acabamento)
                        WHEN 'normal' THEN 1 WHEN 'holofoil' THEN 2
                        WHEN 'reverse holofoil' THEN 3 ELSE 4 END, acabamento
        ) = 1
        ORDER BY retorno DESC, sigla, product_id
    """, [start, end]).df()


def evidence(db, groups, kind="carta", rare=False):
    return db.execute("""
        SELECT data, group_id, sigla, product_id, nome, acabamento, image_url, url,
               market_price_brl, market_price, chave_raw
        FROM exemplares WHERE group_id = ANY(?) AND tipo_produto = ? AND (NOT ? OR rara)
        QUALIFY row_number() OVER (
            PARTITION BY group_id ORDER BY data DESC, market_price DESC, product_id
        ) = 1
        ORDER BY sigla
    """, [list(groups), kind, rare]).df()


def portfolio_metrics(db, fee):
    return db.execute("""
        WITH curvas AS (
            SELECT *, max(valor_brl) OVER (PARTITION BY carteira ORDER BY data) AS pico
            FROM carteira_propria WHERE abs(taxa_venda - ?) < 0.00001
        ), metricas AS (
            SELECT carteira, last(valor_brl ORDER BY data) AS liquidacao,
                   last(retorno_acumulado ORDER BY data) AS retorno,
                   max(1 - valor_brl / nullif(pico, 0)) AS perda_maxima,
                   count(*) FILTER (WHERE preco_carregado) AS dias_carregados
            FROM curvas GROUP BY carteira
        )
        SELECT *, retorno - (SELECT retorno FROM metricas WHERE carteira = 'cdi') AS excesso_sobre_cdi
        FROM metricas
        ORDER BY liquidacao DESC, CASE carteira WHEN 'cdi' THEN 0 ELSE 1 END, carteira
    """, [fee]).df()


def class_score(db, fee, *, strategies=()):
    return db.execute("""
        WITH filtradas AS (
            SELECT *
            FROM carteira_turma
            WHERE abs(taxa_venda - $fee) < 0.00001
               OR (carteira IN ('cdi', 'dolar') AND abs(taxa_venda) < 0.00001)
            QUALIFY row_number() OVER (
                PARTITION BY group_id, carteira, data
                ORDER BY CASE WHEN abs(taxa_venda - $fee) < 0.00001 THEN 0 ELSE 1 END
            ) = 1
        ), datas_iniciais AS (
            SELECT *, min(data) OVER (PARTITION BY group_id) AS dia_inicial
            FROM filtradas
        ), alinhadas AS (
            SELECT *
            FROM datas_iniciais
            WHERE $strategy_count = 0 OR carteira = ANY($strategies)
            QUALIFY count(*) OVER (PARTITION BY group_id, data) >= $strategy_count
        ), curvas AS (
            SELECT *, max(valor_brl) OVER (PARTITION BY group_id, carteira ORDER BY data) AS pico
            FROM alinhadas
        ), metricas AS (
            SELECT group_id, carteira,
                   CASE WHEN $strategy_count = 0 OR min(data) = min(dia_inicial)
                        THEN last(retorno_acumulado ORDER BY data)
                        ELSE last(valor_brl ORDER BY data) / nullif(first(valor_brl ORDER BY data), 0) - 1
                   END AS retorno,
                   max(1 - valor_brl / nullif(pico, 0)) AS perda_maxima,
                   min(data) AS inicio, max(data) AS fim, count(*) AS observacoes
            FROM curvas GROUP BY group_id, carteira
            HAVING count(*) >= 2
        )
        SELECT m.*, coalesce(c.sigla, m.group_id::VARCHAR) AS sigla
        FROM metricas m LEFT JOIN dim_colecao c USING (group_id)
        ORDER BY sigla, carteira
    """, {
        "fee": fee, "strategies": list(strategies), "strategy_count": len(strategies),
    }).df()
