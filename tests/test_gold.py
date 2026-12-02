from datetime import date, datetime
from pathlib import Path

import duckdb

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
