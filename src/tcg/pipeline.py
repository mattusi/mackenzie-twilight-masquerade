"""Rebuild local e publicação sem substituir objetos existentes no RustFS."""

import logging
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from tcg.gold import load_class_portfolios, load_class_silver, publish_gold, stage_gold
from tcg.portfolio import build_portfolio, publish_portfolio
from tcg.silver import publish_silver, read_silver, stage_silver

LOG = logging.getLogger(__name__)


def rebuild(lake, directory="dados", publish=False):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    tables, rejects = read_silver(lake)
    files = stage_silver(tables, rejects, directory)
    through = max(tables["preco_diario"]["data"].to_pylist(), default=None)
    if through is None:
        raise ValueError("O bruto não contém preços válidos para a gold.")
    with TemporaryDirectory(dir=directory) as scratch:
        db_path = Path(scratch) / "lakehouse.duckdb"
        with duckdb.connect(str(db_path)) as db:
            db.execute("INSTALL httpfs")
            load_class_silver(db, files, lake)
            portfolios = build_portfolio(db, float(os.getenv("TAXA_VENDA", "0.15")))
            load_class_portfolios(db, portfolios, lake)
            stage_gold(db, directory)
            counts = db.execute("""
                SELECT count(DISTINCT group_id), count(*) FROM fato_preco_diario
            """).fetchone()
            if publish:
                publish_silver(lake, tables, rejects)
                publish_gold(db, lake, through)
                publish_portfolio(lake, portfolios)
        os.replace(db_path, directory / "lakehouse.duckdb")
    LOG.info("Gold até %s: %d coleções, %d preços; dashboard em %s",
             through, *counts, directory / "lakehouse.duckdb")
