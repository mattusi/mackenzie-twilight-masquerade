"""Carteiras montadas no D0 e avaliadas em BRL com preços disponíveis até o dia."""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
import math

import pyarrow as pa

from tcg.silver import parquet_bytes
from tcg.storage import GROUP, GROUP_ID

BUDGET = Decimal("1000")
STRATEGIES = ("selado", "cesta_raras", "propria", "dolar", "cdi")
COMMON_SCHEMA = pa.schema([
    ("data", pa.date32()), ("group_id", pa.int32()), ("carteira", pa.string()),
    ("valor_brl", pa.float64()), ("retorno_acumulado", pa.float64()), ("taxa_venda", pa.float64()),
])
DETAIL_SCHEMA = COMMON_SCHEMA.append(pa.field("preco_carregado", pa.bool_())).append(
    pa.field("itens_carregados", pa.string())
).append(pa.field("cdi_pendente", pa.bool_()))


@dataclass(frozen=True)
class Asset:
    product_id: int
    acabamento: str
    nome: str
    tipo: str
    categoria: str | None
    rara: bool
    usd: float

    @property
    def key(self):
        return self.product_id, self.acabamento


def dec(value):
    return Decimal(str(value))


def holdings(first_day, ask):
    sealed = sorted((a for a in first_day if a.tipo == "selado"), key=lambda a: (-a.usd, a.product_id))
    cards = sorted((a for a in first_day if a.tipo == "carta"), key=lambda a: (-a.usd, a.product_id))
    box = next((a for a in sealed if a.categoria == "Booster Box"), sealed[0] if sealed else None)

    def cheapest(asset):
        return asset.usd, asset.product_id

    personal = [(a, 100) for a in sorted(
        (a for a in cards if a.rara and a.usd > 1), key=cheapest
    )[:5]]
    if sealed:
        personal.append((min(sealed, key=cheapest), 500))
    plans = {
        "selado": [(box, 1000)] if box else [],
        "cesta_raras": [(a, 100) for a in cards[:10]],
        "propria": personal,
    }
    portfolios, composition = {}, []
    for strategy, plan in plans.items():
        positions = {}
        spent = Decimal(0)
        for item, allocation in plan:
            price = dec(item.usd) * dec(ask)
            quantity = int(Decimal(allocation) // price)
            positions[item.key] = quantity
            spent += quantity * price
            composition.append((strategy, item.product_id, item.acabamento, item.nome,
                                quantity, float(price), float(quantity * price)))
        portfolios[strategy] = (
            {key: quantity for key, quantity in positions.items() if quantity},
            BUDGET - spent,
        )
    return portfolios, composition


def simulate(first_assets, rates, prices_by_day, fee):
    if not math.isfinite(fee) or not 0 <= fee < 1:
        raise ValueError("TAXA_VENDA deve estar no intervalo [0, 1).")
    ask_at_start = rates[0][3] if rates else None
    if not ask_at_start:
        raise ValueError("PTAX indisponível para montar as carteiras no primeiro dia.")
    plans, composition = holdings(first_assets, ask_at_start)
    assets = {a.key: a for a in first_assets}
    last = {}
    cdi_factor = Decimal(1)
    pending = False
    results = []
    for index, (day, ptax_day, bid, _, rate, cdi_published) in enumerate(rates):
        if index:
            cdi_factor *= 1 + dec(rate) / 100
            pending = pending or (ptax_day == day and not cdi_published)
        observed = prices_by_day.get(day, {})
        last.update(observed)
        for fee_case in sorted({0.0, fee}):
            valuations = {
                "cdi": (BUDGET * cdi_factor, []),
                "dolar": (BUDGET / dec(ask_at_start) * dec(bid), []),
            }
            for strategy, (positions, cash) in plans.items():
                gross = sum(quantity * dec(last[key]) for key, quantity in positions.items())
                value = cash * cdi_factor + gross * (1 - dec(fee_case)) * dec(bid)
                carried = [assets[key].nome for key in positions if key not in observed]
                valuations[strategy] = value, carried
            for strategy in STRATEGIES:
                value, carried = valuations[strategy]
                results.append({
                    "data": day, "group_id": GROUP_ID, "carteira": strategy,
                    "valor_brl": float(value), "retorno_acumulado": float(value / BUDGET - 1),
                    "taxa_venda": fee_case, "preco_carregado": bool(carried),
                    "itens_carregados": "; ".join(carried), "cdi_pendente": pending,
                })
    return pa.Table.from_pylist(results, schema=DETAIL_SCHEMA), composition


def build_portfolio(db, fee):
    start, end = db.execute(
        "SELECT min(data), max(data) FROM fato_preco_diario WHERE group_id = ?", [GROUP_ID]
    ).fetchone()
    assets = [Asset(*row) for row in db.execute(
        """SELECT product_id, acabamento, nome, tipo_produto, categoria_selado, rara, market_price
           FROM exemplares WHERE group_id = ? AND data = ?""", [GROUP_ID, start]
    ).fetchall()]
    rates = db.execute(
        """SELECT data, data_ptax, cotacao_compra, cotacao_venda, taxa_dia, cdi_publicado
           FROM fato_cambio_diario WHERE data BETWEEN ? AND ? ORDER BY data""", [start, end]
    ).fetchall()
    prices = defaultdict(dict)
    for day, product, finish, price in db.execute(
        """SELECT data, product_id, acabamento, market_price FROM cotacoes
           WHERE group_id = ? AND market_price > 0 AND isfinite(market_price)""", [GROUP_ID]
    ).fetchall():
        prices[day][product, finish] = price
    table, composition = simulate(assets, rates, prices, fee)
    db.register("carteira_python", table)
    db.execute("CREATE TABLE carteira_propria AS SELECT * FROM carteira_python")
    db.unregister("carteira_python")
    db.execute("""CREATE TABLE composicao (
        carteira VARCHAR, product_id INTEGER, acabamento VARCHAR, nome VARCHAR,
        unidades INTEGER, preco_unitario_brl DOUBLE, alocado_brl DOUBLE
    )""")
    if composition:
        db.executemany("INSERT INTO composicao VALUES (?, ?, ?, ?, ?, ?, ?)", composition)
    return table


def publish_portfolio(lake, table):
    by_day = defaultdict(list)
    for row in table.to_pylist():
        if not row["cdi_pendente"]:
            by_day[row["data"]].append(row)
    for day, rows in by_day.items():
        common = pa.Table.from_pylist(rows, schema=COMMON_SCHEMA)
        lake.put_new(f"gold_turma/carteira/{GROUP}/carteira-{day}.parquet", parquet_bytes(common))
