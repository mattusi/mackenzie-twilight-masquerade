"""Esquema estrela DuckDB sobre os Parquets da turma, por httpfs."""

from pathlib import Path

import pyarrow.parquet as pq

from tcg.silver import CONTRACT, TYPES, parquet_bytes
from tcg.storage import GROUP

GOLD = ("dim_colecao", "dim_produto", "dim_data", "dim_acabamento",
        "fato_cambio_diario", "fato_preco_diario")
PORTFOLIO = ("data", "group_id", "carteira", "valor_brl", "retorno_acumulado", "taxa_venda")


def load_class_silver(db, files, lake=None):
    if lake is not None:
        lake.configure_duckdb(db)
    for name, path in files.items():
        model, types, _, _ = CONTRACT[name]
        prefix = f"silver/{name}/"
        sources = [str(path)]
        if lake is not None:
            sources.extend(
                lake.uri(key) for key in lake.keys(prefix)
                if key.endswith(".parquet") and key.split("/")[2] != GROUP
            )
        columns = ", ".join(
            f'TRY_CAST("{field}" AS {TYPES[kind][1]}) AS "{field}"'
            for field, kind in zip(model.model_fields, types, strict=True)
        )
        db.execute(
            f"""CREATE TEMP TABLE {name} AS
                SELECT {columns}, filename AS arquivo
                FROM read_parquet(?, union_by_name=true, hive_partitioning=false, filename=true)""",
            [sources],
        )
    db.execute(Path(__file__).with_name("gold.sql").read_text())


def load_class_portfolios(db, local, lake):
    cols = ", ".join(PORTFOLIO)
    db.register("carteira_local", local)
    keys = [
        lake.uri(key) for key in lake.keys("gold_turma/carteira/")
        if key.endswith(".parquet") and key.split("/")[2] != GROUP
    ]
    class_query = ""
    if keys:
        class_query = f"""
            UNION ALL
            SELECT data::DATE, group_id::INTEGER, carteira::VARCHAR,
                   valor_brl::DOUBLE, retorno_acumulado::DOUBLE, taxa_venda::DOUBLE,
                   ends_with(filename, '/carteira.parquet') AS canonico
            FROM read_parquet(?, union_by_name=true, hive_partitioning=false, filename=true)
        """
    db.execute(
        f"""CREATE TABLE carteira_turma AS
            SELECT {cols} FROM (
                SELECT {cols}, true AS canonico
                FROM carteira_local WHERE NOT cdi_pendente
                {class_query}
            )
            QUALIFY row_number() OVER (
                PARTITION BY data, group_id, carteira, taxa_venda
                ORDER BY canonico DESC, valor_brl DESC
            ) = 1""",
        [keys] if keys else [],
    )
    db.unregister("carteira_local")


def publish_gold(db, lake, through):
    for name in GOLD:
        table = db.execute(f"SELECT * FROM {name} ORDER BY ALL").to_arrow_table()
        lake.put_new(f"gold/{GROUP}/data={through}/{name}.parquet", parquet_bytes(table))


def stage_gold(db, directory):
    gold = Path(directory) / "gold"
    gold.mkdir(parents=True, exist_ok=True)
    for name in GOLD:
        table = db.execute(f"SELECT * FROM {name} ORDER BY ALL").to_arrow_table()
        pq.write_table(table, gold / f"{name}.parquet", compression="snappy")
