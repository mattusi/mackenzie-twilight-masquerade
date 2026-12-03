"""Importação local de snapshots históricos do TCGCSV."""

from datetime import date, timedelta
from fcntl import LOCK_EX, flock
from hashlib import sha256
import json
import logging
from pathlib import Path
import shutil
import subprocess
import tempfile

import pyarrow as pa
import pyarrow.parquet as pq

from tcg.collect import http_session
from tcg.silver import COLLECTION, parquet_table, parse_price
from tcg.storage import GROUP_ID

LOG = logging.getLogger(__name__)
FIRST_LIVE_DAY = date(2026, 12, 2)
DEFAULT_START = date(2026, 10, 24)
DEFAULT_END = FIRST_LIVE_DAY - timedelta(days=1)
CACHE_DIR = Path.home() / ".local/share/mackenzie-twm/arquivo-tcgcsv"
ARCHIVE_NAME = "arquivo_tcgcsv.parquet"
ARCHIVE_URL = "https://tcgcsv.com/archive/tcgplayer"
SCHEMA = parquet_table("preco_diario", []).drop_columns(["chave_raw"]).schema.append(
    pa.field("arquivo_url", pa.string())
).append(pa.field("membro_arquivo", pa.string())).append(pa.field("sha256_arquivo", pa.string()))


def archive_prices(payload, day, url, member, digest):
    data = json.loads(payload)
    if not data.get("success") or not data.get("results"):
        raise ValueError(f"Arquivo de preços de {day} vazio ou inválido")
    rows = {}
    for result in data["results"]:
        price = parse_price(result, day, member)
        identity = price.product_id, price.acabamento
        row = price.model_dump(exclude={"chave_raw"})
        row.update(fonte="TCGCSV (arquivo)", arquivo_url=url, membro_arquivo=member,
                   sha256_arquivo=digest)
        if identity in rows and rows[identity] != row:
            raise ValueError(f"Preços divergentes no mesmo grão em {day}: {identity}")
        rows[identity] = row
    return list(rows.values())


def extractor():
    if tool := shutil.which("bsdtar"):
        return [tool, "-xOf"]
    if tool := shutil.which("7zz") or shutil.which("7z"):
        return [tool, "x", "-so"]
    raise RuntimeError("Instale 7-Zip ou bsdtar para ler os arquivos .7z do TCGCSV.")


def fetch(session, path, url):
    if path.is_file():
        return True
    with session.get(url, stream=True, timeout=(10, 60)) as response:
        if response.status_code == 404:
            return False
        response.raise_for_status()
        with tempfile.TemporaryDirectory(dir=path.parent) as scratch:
            pending = Path(scratch) / path.name
            with pending.open("wb") as output:
                for block in response.iter_content(64 * 1024):
                    output.write(block)
            with pending.open("rb") as archive:
                if archive.read(6) != b"7z\xbc\xaf\x27\x1c":
                    raise ValueError(f"Resposta não é um arquivo 7z: {url}")
            pending.replace(path)
    return True


def import_archive(directory, start=DEFAULT_START, end=DEFAULT_END, cache=CACHE_DIR):
    if not COLLECTION.data_lancamento <= start <= end < FIRST_LIVE_DAY:
        raise ValueError("Use um intervalo entre 24/05/2024 e 01/12/2026.")
    command = extractor()
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / ARCHIVE_NAME
    rows = []
    missing = []
    with (cache / ".import.lock").open("a") as lock, http_session() as session:
        flock(lock, LOCK_EX)
        for offset in range((end - start).days + 1):
            day = start + timedelta(days=offset)
            archive = cache / f"prices-{day}.ppmd.7z"
            url = f"{ARCHIVE_URL}/{archive.name}"
            if not fetch(session, archive, url):
                missing.append(str(day))
                continue
            member = f"{day}/3/{GROUP_ID}/prices"
            extracted = cache / f"twm-prices-{day}.json"
            if not extracted.is_file():
                payload = subprocess.check_output([*command, str(archive), member])
            else:
                payload = extracted.read_bytes()
            digest = sha256(archive.read_bytes()).hexdigest()
            prices = archive_prices(payload, day, url, member, digest)
            if not extracted.is_file():
                with tempfile.TemporaryDirectory(dir=cache) as scratch:
                    pending = Path(scratch) / extracted.name
                    pending.write_bytes(payload)
                    pending.replace(extracted)
            rows.extend(prices)
            LOG.info("Arquivo %s: %d preços", day, len(prices))
        if not rows:
            raise ValueError("Nenhum snapshot encontrado no intervalo solicitado.")
        with tempfile.TemporaryDirectory(dir=directory) as scratch:
            pending = Path(scratch) / ARCHIVE_NAME
            pq.write_table(pa.Table.from_pylist(rows, schema=SCHEMA), pending, compression="snappy")
            pending.replace(target)
    if missing:
        LOG.warning("Datas ausentes no arquivo do TCGCSV: %s", ", ".join(missing))
    LOG.info("Arquivo local: %d dias e %d preços em %s", len({row["data"] for row in rows}),
             len(rows), target)
    return target
