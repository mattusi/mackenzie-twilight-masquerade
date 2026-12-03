from datetime import date
import json

import pytest
from pydantic import ValidationError

from tcg.silver import parse_price, parse_ptax, read_silver, stage_silver

DAY = date(2026, 12, 2)
PRODUCT = {"groupId": 23473, "productId": 1, "name": "Carta",
           "extendedData": [{"name": "Rarity", "value": "Double Rare"}]}
PRICE = {"productId": 1, "subTypeName": "Normal", "marketPrice": None}


class RawLake:
    def __init__(self):
        prefix = "raw/tcgplayer/group_id=23473/data=2026-12-02"
        self.objects = {
            f"{prefix}/products.json": {"results": [PRODUCT]},
            f"{prefix}/prices.json": {
                "results": [PRICE, PRICE, dict(PRICE, subTypeName="Holofoil", marketPrice="2")]
            },
        }

    def keys(self, prefix):
        return (key for key in self.objects if key.startswith(prefix))

    def read(self, key):
        return json.dumps(self.objects[key]).encode()


def test_preco_nulo_e_validacao_estrita():
    assert parse_price(PRICE, DAY, "raw").market_price is None
    with pytest.raises(ValidationError):
        parse_price(dict(PRICE, marketPrice="2"), DAY, "raw")


def test_contrato_parquet_e_quarentena(tmp_path):
    tables, rejects = read_silver(RawLake())
    assert tables["preco_diario"].num_rows == 1
    assert tables["preco_diario"]["market_price"].null_count == 1
    assert tables["produto"]["tipo_produto"].to_pylist() == ["carta"]
    assert len(rejects) == 2
    assert all(item["motivo"] and item["chave_raw"] for item in rejects)
    assert len(stage_silver(tables, rejects, tmp_path)) == 5


def test_parse_ptax_aceita_fechamento_ptax_e_ignora_intermediario():
    key = "raw/bcb_ptax/group_id=23473/data=2026-12-02/cotacao.json"
    daily = parse_ptax({
        "tipoBoletim": "Fechamento PTAX",
        "cotacaoCompra": 5.5906,
        "cotacaoVenda": 5.5912,
        "dataHoraCotacao": "2026-12-02 13:03:17.77758",
    }, DAY, key)
    assert daily is not None
    assert daily.data == DAY
    assert daily.boletim == "Fechamento"
    assert daily.cotacao_venda == pytest.approx(5.5912)
    period = parse_ptax({
        "tipoBoletim": "Fechamento",
        "cotacaoCompra": 5.5680,
        "cotacaoVenda": 5.5686,
        "dataHoraCotacao": "2026-12-01 13:08:23.326880",
    }, DAY, key)
    assert period is not None and period.boletim == "Fechamento"
    assert parse_ptax({"tipoBoletim": "Abertura"}, DAY, key) is None
    assert parse_ptax({"tipoBoletim": "Intermediário"}, DAY, key) is None
    with pytest.raises(ValueError, match="posterior"):
        parse_ptax({
            "tipoBoletim": "Fechamento PTAX",
            "cotacaoCompra": 5.59,
            "cotacaoVenda": 5.60,
            "dataHoraCotacao": "2026-12-03 13:00:00",
        }, DAY, key)
