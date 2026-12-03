from datetime import date, datetime
from pathlib import Path

import duckdb
import pytest

from tcg.analytics import class_indices, class_score, concentration, ranking, risk_return, sealed_vs_cards

from tcg.gold import load_class_silver
from tcg.silver import COLLECTION, parquet_table, stage_silver


def sample_gold(path):
    raw = "raw/fixture.json"
    oct9, oct13 = date(2026, 10, 9), date(2026, 10, 13)
    days = [date(2026, 10, day) for day in range(9, 14)]
    rows = {
        "colecao": [COLLECTION.model_dump()],
        "produto": [dict(product_id=1, group_id=23473, nome="Carta", tipo_produto="carta",
                         raridade="Double Rare", numero="1", image_url=None, url=None)],
        "preco_diario": [
            dict(data=d, product_id=1, group_id=23473, acabamento="Normal", market_price=10.0,
                 low_price=None, mid_price=None, high_price=None, moeda="USD", fonte="TCGCSV",
                 chave_raw=raw) for d in days
        ],
        "cambio_diario": [
            dict(data=d, cotacao_compra=r - .01, cotacao_venda=r,
                 data_hora_cotacao=datetime.combine(d, datetime.min.time()),
                 boletim="Fechamento", chave_raw=raw) for d, r in [(oct9, 5.0), (oct13, 6.0)]
        ],
        "cdi_diario": [dict(data=oct13, taxa_dia=.05, chave_raw=raw)],
    }
    tables = {name: parquet_table(name, data) for name, data in rows.items()}
    return stage_silver(tables, [], Path(path))


def test_asof_fim_de_semana_feriado_e_dia_util(tmp_path):
    files = sample_gold(tmp_path)
    with duckdb.connect() as db:
        load_class_silver(db, files)
        rows = db.execute(
            "SELECT day(data_ptax), market_price_brl FROM fato_preco_diario ORDER BY data"
        ).fetchall()
        assert rows == [(9, 50.0)] * 4 + [(13, 60.0)]
        assert db.execute(
            "SELECT taxa_dia FROM fato_cambio_diario ORDER BY data"
        ).fetchall() == [(0.0,)] * 4 + [(.05,)]


def test_reprocessamento_preserva_grao(tmp_path):
    files = sample_gold(tmp_path)
    results = []
    for _ in range(2):
        with duckdb.connect() as db:
            load_class_silver(db, files)
            results.append(db.execute("SELECT * FROM fato_preco_diario ORDER BY ALL").fetchall())
    assert results[0] == results[1]
    assert len(results[0]) == 5


def test_rank_decomposto_indices_risco_e_concentracao(tmp_path):
    with duckdb.connect() as db:
        load_class_silver(db, sample_gold(tmp_path))
        db.execute("""UPDATE fato_preco_diario SET market_price = 11, market_price_brl = 66
                      WHERE day(data) = 13""")
        result = ranking(db).iloc[0]
        assert result.retorno_usd == pytest.approx(.1)
        assert result.retorno_cambio == pytest.approx(.2)
        assert result.efeito_cruzado == pytest.approx(.02)
        assert result.retorno_brl == pytest.approx(.32)
        assert result.raw_inicio == result.raw_fim == "raw/fixture.json"
        assert sealed_vs_cards(db, "USD")["Double Rare e superiores"].tolist() == [
            100, 100, 100, 100, 110
        ]
        index = class_indices(db, "BRL", [23473])
        assert index[index["serie"] == "PTAX"].iloc[0].indice == pytest.approx(100)
        assert index[index["serie"] == "TWM"].iloc[-1].indice == pytest.approx(132)
        shares, cards = concentration(db, "BRL", [23473])
        assert shares["participacao"].tolist() == [1]
        assert cards["product_id"].tolist() == [1]
        risk = risk_return(db, "USD", date(2026, 10, 9), date(2026, 10, 13)).iloc[0]
        assert risk.n_retornos == 4
        assert risk.volatilidade == pytest.approx(.05)
        assert risk.retorno == pytest.approx(.1)


def test_placar_turma_inclui_benchmarks_com_taxa_zero():
    with duckdb.connect() as db:
        db.execute("CREATE TABLE dim_colecao (group_id INTEGER, sigla VARCHAR)")
        db.executemany("INSERT INTO dim_colecao VALUES (?, ?)", [(24269, "DRI"), (24325, "BLK")])
        db.execute("""CREATE TABLE carteira_turma (
            data DATE, group_id INTEGER, carteira VARCHAR,
            valor_brl DOUBLE, retorno_acumulado DOUBLE, taxa_venda DOUBLE
        )""")
        rows = []
        for day, mult in [(date(2026, 12, 1), 1.0), (date(2026, 12, 2), 1.02)]:
            for strategy in ("selado", "cesta_raras", "propria"):
                rows.append((day, 24269, strategy, 900.0 * mult, 0.9 * mult - 1, 0.15))
            for strategy in ("cdi", "dolar"):
                rows.append((day, 24269, strategy, 1000.0 * mult, mult - 1, 0.0))
            for fee in (0.0, 0.15):
                for strategy in ("selado", "cesta_raras", "propria", "cdi", "dolar"):
                    rows.append((day, 24325, strategy, 1000.0 * mult, mult - 1, fee))
        db.executemany("INSERT INTO carteira_turma VALUES (?, ?, ?, ?, ?, ?)", rows)
        score = class_score(db, 0.15)
        assert len(score) == 10
        assert set(score.loc[score["sigla"] == "DRI", "carteira"]) == {
            "selado", "cesta_raras", "propria", "cdi", "dolar"
        }
        assert set(score.loc[score["sigla"] == "BLK", "carteira"]) == {
            "selado", "cesta_raras", "propria", "cdi", "dolar"
        }
        pair = class_score(db, 0.15, strategies=("selado", "cdi"))
        returns = pair[pair["sigla"] == "DRI"].set_index("carteira")["retorno"]
        assert returns.to_dict() == pytest.approx({"cdi": .02, "selado": -.082})


def test_placar_compara_as_datas_em_comum_de_cada_par():
    with duckdb.connect() as db:
        db.execute("CREATE TABLE dim_colecao AS SELECT 23473 AS group_id, 'TWM' AS sigla")
        db.execute("""
            CREATE TABLE carteira_turma AS
            SELECT data, 23473 AS group_id, carteira, valor AS valor_brl,
                   valor / 1000 - 1 AS retorno_acumulado, taxa AS taxa_venda
            FROM (VALUES
                (DATE '2026-12-01', 'cdi', 1000.0, 0.0),
                (DATE '2026-12-02', 'cdi', 1000.0, 0.15),
                (DATE '2026-12-02', 'cdi', 999.0, 0.0),
                (DATE '2026-12-03', 'cdi', 1010.0, 0.0),
                (DATE '2026-12-04', 'cdi', 1200.0, 0.0),
                (DATE '2026-12-02', 'selado', 900.0, 0.15),
                (DATE '2026-12-03', 'selado', 990.0, 0.15),
                (DATE '2026-12-03', 'dolar', 1000.0, 0.0)
            ) AS observacoes(data, carteira, valor, taxa)
        """)
        score = class_score(db, .15).set_index("carteira")
        assert score.loc["selado", "retorno"] == pytest.approx(-.01)
        assert score.loc["cdi", "retorno"] == pytest.approx(.20)

        pair = class_score(db, .15, strategies=("selado", "cdi")).set_index("carteira")
        assert pair["inicio"].dt.day.tolist() == [2, 2]
        assert pair["fim"].dt.day.tolist() == [3, 3]
        assert pair["observacoes"].tolist() == [2, 2]
        assert pair.loc["selado", "retorno"] == pytest.approx(.10)
        assert pair.loc["cdi", "retorno"] == pytest.approx(.01)
        assert class_score(db, .15, strategies=("selado", "dolar")).empty
