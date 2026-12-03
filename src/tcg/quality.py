"""Valida o lote próprio antes de expor silver, gold e carteiras."""

from collections import Counter
import json
from math import isclose

from tcg.storage import GROUP_ID

PRICE_GRAIN = "group_id, product_id, acabamento, data"


def validate_batch(db, directory, counts, prices, rejects):
    accepted = Counter(prices["chave_raw"].to_pylist())
    quarantined = Counter(row["chave_raw"] for row in rejects if row["chave_raw"] in counts)
    report = {
        "precos_brutos": sum(counts.values()),
        "precos_silver": sum(accepted.values()),
        "precos_quarentena": sum(quarantined.values()),
    }
    errors = []
    if Counter(counts) != accepted + quarantined:
        errors.append("As contagens do bruto, silver e quarentena divergem por chave.")
    duplicate = db.execute(f"""
        SELECT {PRICE_GRAIN} FROM fato_preco_diario
        GROUP BY {PRICE_GRAIN} HAVING count(*) > 1 LIMIT 1
    """).fetchone()
    if duplicate:
        errors.append(f"Grão duplicado na gold: {duplicate}.")

    db.register("precos_lote", prices)
    try:
        expected = db.execute("""
            SELECT p.data, count(*), count(p.market_price),
                   sum(p.market_price), sum(p.market_price * c.cotacao_venda)
            FROM precos_lote p
            LEFT JOIN fato_cambio_diario c ON p.data = c.data
            GROUP BY p.data ORDER BY p.data
        """).fetchall()
        actual = db.execute("""
            SELECT data, count(*), count(market_price), sum(market_price), sum(market_price_brl)
            FROM fato_preco_diario WHERE group_id = ? GROUP BY data ORDER BY data
        """, [GROUP_ID]).fetchall()
    finally:
        db.unregister("precos_lote")

    if len(expected) != len(actual) or any(
        wanted[:3] != found[:3] or any(
            not same_total(a, b) for a, b in zip(wanted[3:], found[3:], strict=True)
        ) for wanted, found in zip(expected, actual)
    ):
        errors.append("Grão, contagens ou somas em USD/BRL da gold divergem da silver própria.")
    report.update(dias_gold=len(actual), erros=errors)
    (directory / "qualidade.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    if errors:
        raise ValueError("Lote retido. " + " ".join(errors))
    return report


def same_total(expected, actual):
    if expected is None or actual is None:
        return expected is actual
    return isclose(expected, actual, rel_tol=1e-10, abs_tol=1e-9)
