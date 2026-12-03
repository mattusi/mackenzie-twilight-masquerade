"""Painel Streamlit sobre a gold local de Twilight Masquerade."""

import os
from pathlib import Path

import altair as alt
import duckdb
import pandas as pd
import streamlit as st

from tcg import analytics as query
from tcg.archive import ARCHIVE_NAME
from tcg.storage import GROUP_ID

DATABASE = Path(os.environ.get("TCG_DB", "dados/lakehouse.duckdb"))
STRATEGIES = {
    "selado": "Selados", "cesta_raras": "Cesta de raras", "propria": "Carteira própria",
    "dolar": "Dólar", "cdi": "CDI",
}
PRODUCT_COLUMNS = {
    "image_url": st.column_config.ImageColumn("Imagem", width="small"),
    "url": st.column_config.LinkColumn("TCGplayer", display_text="Abrir"),
    "nome": "Produto",
    "acabamento": "Acabamento",
    "sigla": "Coleção",
    "raw_inicio": "Bruto inicial",
    "raw_fim": "Bruto final",
    "chave_raw": "Chave no bruto",
}


def percentage(value):
    return f"{value:+.2%}".replace(".", ",")


def money(value, currency="BRL"):
    prefix = "R$" if currency == "BRL" else "US$"
    text = f"{value:,.2f}".translate(str.maketrans(".,", ",."))
    return f"{prefix} {text}"


def product_table(rows, columns, order=None):
    st.dataframe(rows, column_config=PRODUCT_COLUMNS | columns, hide_index=True,
                 column_order=order, width="stretch", row_height=52)


def index_chart(rows):
    scale = alt.Scale(domain=[98, 102]) if rows["data"].nunique() == 1 else alt.Scale(zero=False)
    return alt.Chart(rows).mark_line(point=True, invalid="break-paths-show-domains").encode(
        x=alt.X("data:T", title="Data", axis=alt.Axis(format="%d/%m", tickCount=8)),
        y=alt.Y("indice:Q", title="Índice", scale=scale, axis=alt.Axis(format=".1f", tickCount=5)),
        color=alt.Color("serie:N", title="Série"),
        size=alt.condition(alt.datum.serie == "TWM", alt.value(3.5), alt.value(1.8)),
        strokeDash=alt.condition(alt.datum.serie == "PTAX", alt.value([5, 4]), alt.value([1, 0])),
        tooltip=[alt.Tooltip("data:T", title="Data", format="%d/%m/%Y"),
                 alt.Tooltip("serie:N", title="Série"), alt.Tooltip("indice:Q", format=".2f")],
    ).properties(height=300)


def own_panels(db, currency, coverage):
    st.subheader("Quais cartas mais subiram ou caíram?")
    ranking = query.ranking(db)
    if ranking.empty:
        st.info("O ranking precisa de dois dias de coleta com preços comparáveis. A data inicial já está no lake.")
    else:
        selected_return = f"retorno_{currency.lower()}"
        prefix = "brl" if currency == "BRL" else "usd"
        pricing = {
            f"{prefix}_inicio": st.column_config.NumberColumn("Preço inicial", format="localized"),
            f"{prefix}_fim": st.column_config.NumberColumn("Último preço", format="localized"),
            "retorno_brl": st.column_config.NumberColumn("Retorno em BRL", format="percent"),
            "retorno_usd": st.column_config.NumberColumn("Efeito da carta (USD)", format="percent"),
            "retorno_cambio": st.column_config.NumberColumn("Efeito do dólar", format="percent"),
            "efeito_cruzado": st.column_config.NumberColumn("Efeito cruzado", format="percent"),
        }
        fields = ["image_url", "nome", "acabamento", f"{prefix}_inicio", f"{prefix}_fim",
                  "retorno_brl", "retorno_usd", "retorno_cambio", "efeito_cruzado", "url"]
        st.caption("Cartas acima de US$ 1 no primeiro dia com preço no mesmo acabamento no último dia.")
        groups = [
            ("Maiores altas", ranking[ranking[selected_return] > 0].nlargest(10, selected_return)),
            ("Maiores quedas", ranking[ranking[selected_return] < 0].nsmallest(10, selected_return)),
        ]
        for label, data in groups:
            st.markdown(f"**{label}**")
            if data.empty:
                st.caption("Nenhuma carta elegível.")
            else:
                product_table(data, pricing, fields)
        with st.expander("Rastrear as linhas do ranking"):
            product_table(pd.concat([data for _, data in groups]), {},
                          ["product_id", "nome", "acabamento", "raw_inicio", "raw_fim"])

    st.subheader("Selados ou cartas raras?")
    indices = query.sealed_vs_cards(db, currency).melt(
        id_vars="data", var_name="serie", value_name="indice"
    )
    st.caption("Média dos selados e soma das cartas Double Rare ou superiores, com base 100 no primeiro dia.")
    st.altair_chart(index_chart(indices), width="stretch", key="selados")
    if indices["data"].nunique() < 2:
        st.caption("Base registrada. A comparação de retorno começa na próxima observação.")
    with st.expander("Produtos de referência e linhas de origem"):
        examples = pd.concat([query.evidence(db, [GROUP_ID], "selado"),
                              query.evidence(db, [GROUP_ID], "carta", rare=True)])
        product_table(examples, {}, ["image_url", "nome", "acabamento", "url", "chave_raw"])

    st.subheader("Onde está concentrado o valor?")
    option = st.radio("Coleções da concentração", ["Twilight Masquerade", "Turma"], horizontal=True)
    groups = coverage["group_id"].tolist() if option == "Turma" else [GROUP_ID]
    shares, threshold = query.concentration(db, currency, groups)
    chart = alt.Chart(shares).mark_bar().encode(
        y=alt.Y("sigla:N", title=None),
        x=alt.X("participacao:Q", stack="normalize", title="Participação no valor",
                axis=alt.Axis(format="%")),
        color=alt.Color("raridade:N", title="Raridade"),
        tooltip=["sigla:N", "raridade:N", alt.Tooltip("participacao:Q", format=".1%")],
    ).properties(height=max(150, len(groups) * 26))
    st.altair_chart(chart, width="stretch", key="concentracao")
    counts = threshold.groupby("sigla", as_index=False).agg(cartas=("product_id", "size"))
    if not counts.empty:
        st.dataframe(counts, hide_index=True, column_config={
            "sigla": "Coleção", "cartas": "Cartas que atingem 80% do valor"
        })
        with st.expander("Ver cartas e preços do grupo que atinge 80%"):
            product_table(threshold, {"valor": currency},
                          ["sigla", "image_url", "nome", "raridade", "valor", "url", "chave_raw"])


def class_panels(db, currency, coverage, own):
    st.subheader("Qual coleção valorizou mais na mesma janela?")
    latest = own["fim"]
    active = coverage.loc[(coverage["inicio"] <= latest) & (coverage["fim"] >= latest), "sigla"].tolist()
    selected = st.multiselect("Coleções na janela comum", coverage["sigla"].tolist(), default=active)
    groups = coverage.loc[coverage["sigla"].isin(selected), "group_id"].tolist()
    if not groups:
        st.info("Selecione coleções para comparar o histórico.")
    else:
        indices = query.class_indices(db, currency, groups)
        if indices.empty:
            st.info("As coleções selecionadas ainda não têm uma data com preços em comum.")
        else:
            st.altair_chart(index_chart(indices), width="stretch", key="turma")
            if indices["data"].nunique() > 1:
                last = indices[indices["data"] == indices["data"].max()]
                top = last[last["serie"] != "PTAX"].nlargest(1, "indice").iloc[0]
                start, end = indices["data"].agg(["min", "max"])
                st.caption(f"{top.serie} liderou com {percentage(top.indice / 100 - 1)} "
                           f"de {start:%d/%m/%Y} a {end:%d/%m/%Y}, em {currency}.")
            else:
                st.caption("As coleções selecionadas têm um dia em comum. Para ver séries mais longas, compare coleções que começaram antes de TWM.")
            with st.expander("Exemplar de referência por coleção"):
                product_table(query.evidence(db, groups), {},
                              ["sigla", "image_url", "nome", "acabamento", "url", "chave_raw"])
    with st.expander("Cobertura por coleção"):
        st.dataframe(coverage.drop(columns="group_id"), hide_index=True, column_config={
            "sigla": "Coleção", "inicio": st.column_config.DateColumn("Primeiro dia", format="DD/MM/YYYY"),
            "fim": st.column_config.DateColumn("Último dia", format="DD/MM/YYYY"),
            "observacoes": "Dias observados",
        })

    st.subheader("Quais cartas renderam mais para o risco assumido?")
    first = coverage["inicio"].min().date()
    last = coverage["fim"].max().date()
    period = st.date_input("Período de risco e retorno", (first, last), min_value=first,
                           max_value=last, format="DD/MM/YYYY")
    if len(period) != 2:
        st.caption("Selecione a data inicial e a final.")
        return
    risk = query.risk_return(db, currency, *period)
    st.caption("Cartas acima de US$ 5 na primeira observação da janela. A volatilidade usa pelo menos dois retornos de dias consecutivos. Passe o cursor sobre uma carta para ver seus dados.")
    if risk.empty:
        st.info("Ainda faltam observações diárias consecutivas nesse período.")
        return
    chart = alt.Chart(risk).mark_circle(size=68, opacity=0.72).encode(
        x=alt.X("volatilidade:Q", title="Volatilidade diária", axis=alt.Axis(format="%")),
        y=alt.Y("retorno:Q", title=f"Retorno em {currency}", axis=alt.Axis(format="%")),
        color=alt.Color("sigla:N", title="Coleção"), href="url:N",
        tooltip=[alt.Tooltip("nome:N", title="Carta"), alt.Tooltip("image_url:N", title="image"),
                 alt.Tooltip("acabamento:N", title="Acabamento"),
                 alt.Tooltip("inicio:T", title="Primeiro preço", format="%d/%m/%Y"),
                 alt.Tooltip("fim:T", title="Último preço", format="%d/%m/%Y"),
                 alt.Tooltip("retorno:Q", title="Retorno", format=".1%"),
                 alt.Tooltip("volatilidade:Q", title="Volatilidade", format=".1%")],
    ).properties(height=350)
    st.altair_chart(chart, width="stretch", key="risco")
    chosen = st.selectbox("Carta no gráfico", options=risk.index,
                          format_func=lambda index: f"{risk.at[index, 'sigla']} · {risk.at[index, 'nome']}")
    product_table(risk.loc[[chosen]], {
        "retorno": st.column_config.NumberColumn("Retorno", format="percent"),
        "volatilidade": st.column_config.NumberColumn("Volatilidade diária", format="percent"),
    }, ["sigla", "image_url", "nome", "acabamento", "retorno", "volatilidade", "url", "raw_inicio", "raw_fim"])


def portfolio_panel(db):
    st.subheader("O que teria acontecido com R$ 1.000?")
    rows = db.execute("SELECT * FROM carteira_propria ORDER BY data, carteira, taxa_venda").df()
    fees = sorted(rows["taxa_venda"].unique())
    fee = st.radio("Taxa nas métricas", fees, index=len(fees) - 1, horizontal=True,
                   format_func=lambda value: f"{value:.0%} de taxa de venda")
    metrics = query.portfolio_metrics(db, fee)
    winner = metrics.iloc[0]
    st.metric(STRATEGIES[winner.carteira], money(winner.liquidacao), percentage(winner.retorno))
    metrics["carteira"] = metrics["carteira"].map(STRATEGIES)
    st.dataframe(metrics, hide_index=True, column_config={
        "carteira": "Carteira",
        "liquidacao": st.column_config.NumberColumn("Liquidação em R$", format="localized"),
        "retorno": st.column_config.NumberColumn("Retorno", format="percent"),
        "excesso_sobre_cdi": st.column_config.NumberColumn("Excesso sobre CDI", format="percent"),
        "perda_maxima": st.column_config.NumberColumn("Perda máxima", format="percent"),
        "dias_carregados": "Dias com preço anterior",
    })
    zero_units = [
        STRATEGIES[row[0]] for row in db.execute("""
            SELECT carteira, coalesce(sum(unidades), 0) AS total_unidades
            FROM composicao GROUP BY carteira ORDER BY carteira
        """).fetchall()
        if row[1] == 0 and row[0] in STRATEGIES
    ]
    if zero_units:
        st.info(
            "Sob a regra literal de unidades inteiras no D0 (R$ 1.000 no total e R$ 100 por carta na cesta), "
            f"{', '.join(zero_units)} compraram 0 unidades e permanecem 100% em caixa rendendo CDI."
        )
    rows["estrategia"] = rows["carteira"].map(STRATEGIES)
    rows["taxa"] = rows["taxa_venda"].map(lambda value: f"{value:.0%}")
    chart = alt.Chart(rows).encode(
        x=alt.X("data:T", title="Data"), y=alt.Y("valor_brl:Q", title="Liquidação (R$)",
                                              scale=alt.Scale(zero=False)),
        color=alt.Color("estrategia:N", title="Carteira"),
        tooltip=[alt.Tooltip("data:T", title="Data", format="%d/%m/%Y"), "estrategia:N", "taxa:N",
                 alt.Tooltip("valor_brl:Q", title="Valor em R$", format=".2f"),
                 alt.Tooltip("itens_carregados:N", title="Itens com preço anterior")],
    )
    layers = chart.mark_line(point=True).encode(strokeDash=alt.StrokeDash("taxa:N", title="Taxa"))
    carried = chart.transform_filter("datum.preco_carregado").mark_point(shape="diamond", filled=True, size=110)
    st.altair_chart((layers + carried).properties(height=310), width="stretch", key="carteiras")
    if rows["cdi_pendente"].any():
        st.caption("Os dias mais recentes estão provisórios até a publicação do CDI.")
    if rows["preco_carregado"].any():
        st.caption("Losangos marcam dias em que a carteira usou o último preço de algum item.")
    st.caption("Compra pela PTAX de venda, liquidação pela PTAX de compra e juros CDI sobre o caixa.")
    with st.expander("Composição definida no primeiro dia"):
        composition = db.execute("""
            SELECT s.*, p.image_url, p.url FROM composicao s JOIN dim_produto p USING (product_id)
            WHERE p.group_id = ? ORDER BY s.carteira, s.alocado_brl DESC
        """, [GROUP_ID]).df()
        composition["carteira"] = composition["carteira"].map(STRATEGIES)
        product_table(composition, {"carteira": "Carteira", "unidades": "Unidades",
                                    "preco_unitario_brl": "Preço unitário em R$",
                                    "alocado_brl": "Gasto em R$"},
                      ["carteira", "image_url", "nome", "acabamento", "unidades",
                       "preco_unitario_brl", "alocado_brl", "url"])
    st.markdown("#### Placar da turma")
    score = query.class_score(db, fee)
    if score.empty:
        st.info("O placar precisa de duas datas publicadas por coleção na taxa selecionada.")
        return
    st.caption("Cada comparação usa as datas finalizadas em comum das duas estratégias.")
    left, middle, right = st.columns(3)
    for col, a, b, label in [
        (left, "selado", "cdi", "Selados acima do CDI"),
        (middle, "cesta_raras", "dolar", "Cesta de raras acima do dólar"),
    ]:
        compared = query.class_score(db, fee, strategies=(a, b))
        pairs = compared.pivot(index="group_id", columns="carteira", values="retorno")
        pairs = pairs.reindex(columns=[a, b]).dropna()
        col.metric(label, f"{(pairs[a] > pairs[b]).sum()}/{len(pairs)} coleções")
    assets = score[score["carteira"].isin(["selado", "cesta_raras", "propria"])]
    if not assets.empty:
        best = assets.sort_values(["perda_maxima", "retorno"], ascending=[True, False]).iloc[0]
        right.metric("Menor perda máxima em TCG", f"{best.sigla} · {STRATEGIES[best.carteira]}",
                     f"{best.perda_maxima:.2%}", delta_color="off")
    score["carteira"] = score["carteira"].map(STRATEGIES)
    st.dataframe(score.drop(columns="group_id"), hide_index=True, column_config={
        "sigla": "Coleção", "carteira": "Carteira", "retorno": st.column_config.NumberColumn("Retorno", format="percent"),
        "perda_maxima": st.column_config.NumberColumn("Perda máxima", format="percent"),
        "inicio": st.column_config.DateColumn("Primeiro dia", format="DD/MM/YYYY"),
        "fim": st.column_config.DateColumn("Último dia", format="DD/MM/YYYY"),
        "observacoes": "Dias publicados",
    })



def archive_panel(db):
    st.subheader("Preços anteriores à primeira coleta")
    st.caption("Snapshots do TCGCSV importados posteriormente, em USD. A coleta diária do projeto começou em 02/12/2026.")
    parquet = DATABASE.with_name(ARCHIVE_NAME)
    if not parquet.is_file():
        parquet = Path(__file__).resolve().parents[1] / "historico" / ARCHIVE_NAME
    if not parquet.is_file():
        st.info("Para abrir o arquivo local, execute `PYTHONPATH=src uv run --locked python -m tcg importar-arquivo`.")
        return
    path = str(parquet)
    start, end, days = db.execute(
        "SELECT min(data), max(data), count(DISTINCT data) FROM read_parquet(?)", [path]
    ).fetchone()
    st.caption(f"{days} snapshots disponíveis, de {start:%d/%m/%Y} a {end:%d/%m/%Y}.")
    options = db.execute("""
        WITH arquivados AS (
            SELECT product_id, max(market_price) AS maximo FROM read_parquet(?) GROUP BY product_id
        )
        SELECT a.product_id, coalesce(p.nome, 'Produto ' || a.product_id), p.image_url, p.url
        FROM arquivados a LEFT JOIN dim_produto p
            ON p.product_id = a.product_id AND p.group_id = ?
        ORDER BY (p.tipo_produto = 'carta') DESC NULLS LAST, a.maximo DESC NULLS LAST, a.product_id
    """, [path, GROUP_ID]).fetchall()
    products = {product_id: (name, image, url) for product_id, name, image, url in options}
    product_id = st.selectbox("Produto no arquivo", products, format_func=lambda key: products[key][0])
    name, image, url = products[product_id]
    if image:
        st.image(image, width=100, caption=name)
    if url:
        st.link_button("Abrir no TCGplayer", url)
    prices = db.execute("""
        WITH precos AS (
            SELECT * FROM read_parquet(?) WHERE product_id = ?
        ), acabamentos AS (
            SELECT DISTINCT acabamento FROM precos
        )
        SELECT d.data::DATE AS data, a.acabamento, p.market_price,
               p.arquivo_url, p.membro_arquivo, p.sha256_arquivo
        FROM generate_series(?::DATE, ?::DATE, INTERVAL 1 DAY) AS d(data)
        CROSS JOIN acabamentos a LEFT JOIN precos p USING (data, acabamento)
        ORDER BY d.data, a.acabamento
    """, [path, product_id, start, end]).df()
    plot = alt.Chart(prices).mark_line(point=True, invalid="break-paths-show-domains").encode(
        x=alt.X("data:T", title="Data do snapshot", axis=alt.Axis(format="%d/%m")),
        y=alt.Y("market_price:Q", title="Preço de mercado (US$)", scale=alt.Scale(zero=False)),
        color=alt.Color("acabamento:N", title="Acabamento"),
        tooltip=[alt.Tooltip("data:T", title="Data", format="%d/%m/%Y"),
                 alt.Tooltip("acabamento:N", title="Acabamento"),
                 alt.Tooltip("market_price:Q", title="Preço (US$)", format=".2f")],
    ).properties(height=320)
    st.altair_chart(plot, width="stretch", key="arquivo")
    with st.expander("Proveniência dos preços arquivados"):
        st.caption("A identificação do produto usa o catálogo da coleção. A data e o preço vêm do arquivo diário.")
        st.dataframe(prices[prices["arquivo_url"].notna()], hide_index=True, column_config={
            "data": st.column_config.DateColumn("Data do snapshot", format="DD/MM/YYYY"),
            "acabamento": "Acabamento", "market_price": "Preço de mercado (US$)",
            "arquivo_url": "URL do arquivo", "membro_arquivo": "Caminho no arquivo",
            "sha256_arquivo": "SHA-256 do arquivo",
        })


def main():
    st.set_page_config(page_title="Twilight Masquerade · Mercado Pokémon TCG", page_icon="📈", layout="wide")
    st.title("Twilight Masquerade")
    st.caption("Pokémon TCG · Preços do TCGplayer, câmbio e CDI do Banco Central")
    if not DATABASE.is_file():
        st.info("Gere o lakehouse com `PYTHONPATH=src uv run --locked python -m tcg reconstruir`.")
        return
    with duckdb.connect(str(DATABASE), read_only=True) as db:
        coverage = query.coverage(db)
        own = coverage.loc[coverage["group_id"] == GROUP_ID].iloc[0]
        currency = st.sidebar.radio("Moeda das análises", ["BRL", "USD"], format_func=lambda code: {
            "BRL": "Real (R$)", "USD": "Dólar (US$)"
        }[code])
        st.sidebar.caption("Os limites de preço usam USD. A carteira é liquidada em reais.")
        a, b, c = st.columns(3)
        a.metric("Última coleta TWM", f"{own.fim:%d/%m/%Y}")
        b.metric("Dias observados TWM", int(own.observacoes))
        c.metric("Coleções com preços", len(coverage))
        windows = pd.date_range(own.inicio, own.fim)
        available = db.execute("SELECT DISTINCT data FROM fato_preco_diario WHERE group_id = ?", [GROUP_ID]).df()
        gaps = windows.difference(available["data"])
        if not gaps.empty:
            st.warning("Dias sem coleta válida: " + ", ".join(gaps.strftime("%d/%m/%Y")))
        collection, classroom, portfolio, archive = st.tabs([
            "Minha coleção", "Histórico da turma", "Carteira de R$ 1.000", "Arquivo TCGCSV",
        ])
        with collection:
            own_panels(db, currency, coverage)
        with classroom:
            class_panels(db, currency, coverage, own)
        with portfolio:
            portfolio_panel(db)
        with archive:
            archive_panel(db)
    st.caption("Preços de mercado nos EUA. A simulação usa PTAX e CDI bruto e desconsidera frete, IOF e tributos.")


if __name__ == "__main__":
    main()
