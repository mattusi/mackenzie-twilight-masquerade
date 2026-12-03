from datetime import date

import pytest

from tcg.portfolio import Asset, simulate

D0, D1, D2 = [date(2026, 10, d) for d in (9, 10, 13)]
BOX = Asset(10, "Normal", "Booster Box", "selado", "Booster Box", False, 100)
CARD = Asset(11, "Holofoil", "Rara", "carta", None, True, 9)
RATES = [(D0, D0, 4.9, 5.0, 0.05, True), (D1, D0, 4.9, 5.0, 0.0, False),
         (D2, D2, 5.9, 6.0, 0.05, True)]


def quote(table, day, strategy, fee=.15):
    return next(row for row in table.to_pylist()
                if row["data"] == day and row["carteira"] == strategy and row["taxa_venda"] == fee)


def test_carteiras_usam_unidades_inteiras_ptax_taxa_preco_anterior_e_cdi():
    prices = {D0: {BOX.key: 100, CARD.key: 9}, D2: {BOX.key: 110}}
    table, chosen = simulate([BOX, CARD], RATES, prices, .15)
    assert len(table) == 30
    assert ("selado", 10, "Normal", "Booster Box", 2, 500.0, 1000.0) in chosen
    assert quote(table, D0, "selado")["valor_brl"] == pytest.approx(833)
    assert quote(table, D0, "selado", 0)["valor_brl"] == pytest.approx(980)
    assert quote(table, D1, "selado")["preco_carregado"]
    assert quote(table, D1, "cdi")["valor_brl"] == 1000
    assert quote(table, D2, "cdi")["valor_brl"] == pytest.approx(1000.5)
    assert quote(table, D2, "dolar")["valor_brl"] == pytest.approx(1180)
    assert quote(table, D2, "cesta_raras")["valor_brl"] == pytest.approx(910 * 1.0005 + 2 * 9 * .85 * 5.9)


def test_preco_futuro_nao_muda_composicao_e_cdi_atrasado_e_provisorio():
    opening = {D0: {BOX.key: 100, CARD.key: 9}}
    base, initial = simulate([BOX, CARD], RATES[:1], opening, 0.15)
    future = {**opening, D2: {BOX.key: 200, (99, "Normal"): 10000}}
    waiting = [*RATES[:2], (D2, D2, 5.9, 6, 0.0, False)]
    extended, extended_composition = simulate([BOX, CARD], waiting, future, 0.15)
    assert initial == extended_composition
    assert base.to_pylist() == extended.to_pylist()[:10]
    assert quote(extended, D2, "cdi")["cdi_pendente"]
