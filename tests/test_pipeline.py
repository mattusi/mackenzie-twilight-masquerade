from datetime import date
from hashlib import sha256
import json
import sys

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from tcg import __main__ as cli, pipeline
from tcg.backup import backup_raw
from tcg.storage import GROUP


class FixtureLake:
    def __init__(self):
        self.objects = {}

    def add(self, source, day, filename, content):
        self.objects[f"raw/{source}/{GROUP}/data={day}/{filename}"] = json.dumps(content).encode()

    def exists(self, key):
        return key in self.objects

    def keys(self, prefix):
        return [key for key in self.objects if key.startswith(prefix)]

    def read(self, key):
        return self.objects[key]

    def put_new(self, key, content, content_type=None):
        if self.exists(key):
            return False
        self.objects[key] = content
        return True

    def put_derived(self, key, content, content_type=None):
        if key.startswith("raw/"):
            raise ValueError(f"Sobrescrita proibida no bruto: {key}")
        self.objects[key] = content
        return True

    def configure_duckdb(self, db):
        """O lote próprio vem de Parquets locais e não precisa de httpfs."""

    def uri(self, key):
        return key


@pytest.fixture
def lake():
    lake = FixtureLake()
    for day, market, exchange in [("2026-12-02", 10.0, 5.1), ("2026-12-03", 12.0, 5.2)]:
        lake.add("tcgplayer", day, "products.json", {"results": [{
            "groupId": 23473, "productId": 1, "name": "Carta",
            "extendedData": [{"name": "Rarity", "value": "Double Rare"}],
        }]})
        lake.add("tcgplayer", day, "prices.json", {"results": [
            {"productId": 1, "subTypeName": "Normal", "marketPrice": market},
            {"productId": 99, "subTypeName": "Normal", "marketPrice": 1},
        ]})
        lake.add("bcb_ptax", day, "cotacao.json", {"value": [
            {"tipoBoletim": "Abertura"},
            {"tipoBoletim": "Fechamento PTAX", "cotacaoCompra": 5.0, "cotacaoVenda": exchange,
             "dataHoraCotacao": f"{day} 13:00:00"},
        ]})
    lake.add("bcb_cdi", "2026-12-02", "cdi.json", [{"data": "02/12/2026", "valor": "0.05"}])
    return lake


def test_rebuild_reconcilia_publica_e_finaliza_cdi(tmp_path, lake):
    pipeline.rebuild(lake, tmp_path, publish=True)
    report = json.loads((tmp_path / "qualidade.json").read_text())
    assert report == {
        "precos_brutos": 4, "precos_silver": 2, "precos_quarentena": 2,
        "dias_gold": 2, "erros": [],
    }
    portfolio_key = f"gold_turma/carteira/{GROUP}/carteira.parquet"
    cambio_key = f"silver/cambio_diario/{GROUP}/cambio.parquet"
    assert lake.keys(f"silver/cambio_diario/{GROUP}/") == [cambio_key]
    cambio_rows = pq.read_table(pa.BufferReader(lake.read(cambio_key))).to_pylist()
    assert [row["data"] for row in cambio_rows] == [date(2026, 12, 2), date(2026, 12, 3)]
    first_rows = pq.read_table(pa.BufferReader(lake.read(portfolio_key))).to_pylist()
    assert len(first_rows) == 10
    assert {row["data"] for row in first_rows} == {date(2026, 12, 2)}
    lake.add("bcb_cdi", "2026-12-04", "cdi-reconciliacao-fixture.json",
             [{"data": "03/12/2026", "valor": "0.05"}])
    pipeline.rebuild(lake, tmp_path, publish=True)
    assert lake.keys(f"silver/cambio_diario/{GROUP}/") == [cambio_key]
    all_rows = pq.read_table(pa.BufferReader(lake.read(portfolio_key))).to_pylist()
    assert len(all_rows) == 20
    assert {row["data"] for row in all_rows} == {date(2026, 12, 2), date(2026, 12, 3)}
    assert [row for row in all_rows if row["data"] == date(2026, 12, 2)] == first_rows
    with duckdb.connect(str(tmp_path / "lakehouse.duckdb"), read_only=True) as db:
        assert db.execute("SELECT count(*) FROM fato_preco_diario").fetchone() == (2,)
        assert not db.execute("SELECT bool_or(cdi_pendente) FROM carteira_propria").fetchone()[0]


def test_portao_retem_gold_divergente(lake, tmp_path, monkeypatch):
    pipeline.rebuild(lake, tmp_path)
    previous = (tmp_path / "lakehouse.duckdb").read_bytes()
    normal = pipeline.load_class_silver

    def corrupt(db, files, storage):
        normal(db, files, storage)
        db.execute("UPDATE fato_preco_diario SET market_price_brl = market_price")
        db.execute("INSERT INTO fato_preco_diario SELECT * FROM fato_preco_diario LIMIT 1")

    monkeypatch.setattr(pipeline, "load_class_silver", corrupt)
    with pytest.raises(ValueError, match="Lote retido"):
        pipeline.rebuild(lake, tmp_path, publish=True)
    assert (tmp_path / "lakehouse.duckdb").read_bytes() == previous
    assert not lake.keys("gold/") and not lake.keys("silver/")
    errors = json.loads((tmp_path / "qualidade.json").read_text())["erros"]
    assert any("duplicado" in error for error in errors)
    assert any("somas" in error for error in errors)


def test_portao_rejeita_bruto_sem_correspondencia(lake, tmp_path, monkeypatch):
    real = pipeline.read_silver

    def wrong_count(storage, counts):
        silver, rejects = real(storage, counts)
        counts[next(iter(counts))] += 1
        return silver, rejects

    monkeypatch.setattr(pipeline, "read_silver", wrong_count)
    with pytest.raises(ValueError, match="contagens do bruto"):
        pipeline.rebuild(lake, tmp_path, publish=True)
    assert not lake.keys("gold/")


def test_backup_usa_bruto_e_protege_copia_local(lake, tmp_path):
    path = backup_raw(lake, tmp_path)
    original = path.read_text()
    assert len(original.splitlines()) == len(lake.objects)
    assert backup_raw(lake, tmp_path).read_text() == original
    key = next(iter(lake.objects))
    assert sha256(lake.read(key)).hexdigest() in original
    (tmp_path / key).write_text("conteúdo local divergente")
    with pytest.raises(ValueError, match="backup diverge"):
        backup_raw(lake, tmp_path)


@pytest.mark.parametrize("argv", [
    ["executar", "--dia", "2026-12-02"],
    ["reconstruir", "--reconciliar-cdi"],
    ["executar", "--destino", "/tmp"],
    ["importar-arquivo", "--publicar"],
    ["coletar", "--inicio", "2026-12-02"],
])
def test_cli_recusa_argumentos_incompativeis(monkeypatch, argv):
    monkeypatch.setattr(sys, "argv", ["tcg", *argv])
    with pytest.raises(SystemExit, match="2"):
        cli.main()


def test_cli_backup_replay_rebuild_e_reconciliacao(lake, tmp_path, monkeypatch):
    from tcg import archive

    calls = []
    monkeypatch.setattr(cli.Lake, "from_env", lambda: lake)
    monkeypatch.setattr(cli, "collect", lambda storage, **args: calls.append(args))
    monkeypatch.setattr(cli, "reconcile_cdi", lambda storage: calls.append("cdi"))
    monkeypatch.setattr(archive, "import_archive", lambda *args: calls.append("arquivo"))
    for argv in [
        ["coletar", "--dia", "2026-12-02"],
        ["backup", "--destino", str(tmp_path / "backup")],
        ["reconstruir", "--publicar", "--reconciliar-cdi", "--dados", str(tmp_path / "dados")],
        ["importar-arquivo"],
    ]:
        monkeypatch.setattr(sys, "argv", ["tcg", *argv])
        cli.main()
    assert calls == [{"day": date(2026, 12, 2), "replay": True}, "cdi", "arquivo"]
    assert (tmp_path / "backup" / "rustfs.txt").exists()
    assert (tmp_path / "dados" / "lakehouse.duckdb").exists()
