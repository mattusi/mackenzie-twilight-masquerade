from datetime import date
from hashlib import sha256
import json

import pyarrow.parquet as pq
import pytest

from tcg import archive


def test_arquivo_preserva_data_nulos_e_proveniencia_reusando_cache(tmp_path, monkeypatch):
    day = date(2026, 10, 24)
    original = tmp_path / f"prices-{day}.ppmd.7z"
    original.write_bytes(b"arquivo de teste")
    archived = tmp_path / f"twm-prices-{day}.json"
    archived.write_text(json.dumps({"success": True, "results": [
        {"productId": 550258, "subTypeName": "Holofoil", "marketPrice": 262.81},
        {"productId": 2, "subTypeName": "Normal", "marketPrice": None},
    ]}))
    monkeypatch.setattr(archive, "extractor", lambda: ["unneeded"])
    monkeypatch.setattr("requests.Session.get", lambda *args, **kwargs: pytest.fail("Cache ignorado"))
    output = archive.import_archive(tmp_path / "dados", day, day, tmp_path)
    rows = pq.read_table(output).to_pylist()
    assert len(rows) == 2
    assert rows[0]["data"] == day
    assert rows[0]["market_price"] == pytest.approx(262.81)
    assert rows[0]["group_id"] == 23473
    assert rows[0]["membro_arquivo"] == "2026-10-24/3/23473/prices"
    assert rows[0]["arquivo_url"].endswith(original.name)
    assert rows[0]["sha256_arquivo"] == sha256(original.read_bytes()).hexdigest()
    assert rows[0]["fonte"] == "TCGCSV (arquivo)"
    assert rows[1]["market_price"] is None
    rebuilt = archive.import_archive(tmp_path / "dados", day, day, tmp_path)
    assert pq.read_table(rebuilt).to_pylist() == rows


def test_arquivo_preserva_inicio_da_coleta_diaria(tmp_path):
    with pytest.raises(ValueError, match="01/12/2026"):
        archive.import_archive(tmp_path, archive.FIRST_LIVE_DAY, archive.FIRST_LIVE_DAY)
