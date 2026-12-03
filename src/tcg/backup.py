"""Copia apenas o bruto próprio e gera uma listagem local com hashes."""

from hashlib import sha256
import logging
from pathlib import Path
from tempfile import TemporaryDirectory

from tcg.storage import GROUP

LOG = logging.getLogger(__name__)
DEFAULT_BACKUP = Path.home() / ".local/share/mackenzie-twm/backup_raw"


def backup_raw(lake, destination):
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    manifest = []
    for source in ("tcgplayer", "bcb_ptax", "bcb_cdi"):
        for key in sorted(lake.keys(f"raw/{source}/{GROUP}/")):
            path = (destination / key).resolve()
            if not path.is_relative_to(destination):
                raise ValueError(f"Chave fora do diretório de backup: {key}")
            body = lake.read(key)
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.is_file():
                with TemporaryDirectory(dir=path.parent) as scratch:
                    pending = Path(scratch) / path.name
                    pending.write_bytes(body)
                    try:
                        path.hardlink_to(pending)
                    except FileExistsError:
                        pass
            if path.read_bytes() != body:
                raise ValueError(f"O backup diverge do bruto em {key}.")
            manifest.append(f"{sha256(body).hexdigest()}  {key}")
    if not manifest:
        raise ValueError("Nenhum objeto bruto próprio para copiar.")
    with TemporaryDirectory(dir=destination) as scratch:
        report = Path(scratch) / "rustfs.txt"
        report.write_text("\n".join(manifest) + "\n")
        report.replace(destination / report.name)
    LOG.info("Backup de %d objetos em %s", len(manifest), destination)
    return destination / "rustfs.txt"
