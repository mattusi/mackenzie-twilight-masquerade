"""Validação, tipagem e publicação das cinco tabelas do contrato comum."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime
from hashlib import sha256
import json
import logging
from pathlib import Path
from typing import Annotated, Literal

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from tcg.storage import GROUP, GROUP_ID

LOG = logging.getLogger(__name__)
PositiveId = Annotated[int, Field(strict=True, gt=0, le=2_147_483_647)]
Price = Annotated[float, Field(strict=True, ge=0, allow_inf_nan=False)]
Rate = Annotated[float, Field(strict=True, gt=0, allow_inf_nan=False)]
Label = Annotated[str, Field(min_length=1)]
WebURL = Annotated[str, Field(pattern=r"^https?://")]


class Record(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class Colecao(Record):
    group_id: PositiveId
    nome: Label
    sigla: Label
    data_lancamento: date
    responsavel: Label


class Produto(Record):
    product_id: PositiveId
    group_id: PositiveId
    nome: Label
    tipo_produto: Literal["carta", "selado"]
    raridade: str | None
    numero: str | None
    image_url: WebURL | None
    url: WebURL | None


class Preco(Record):
    data: date
    product_id: PositiveId
    group_id: PositiveId
    acabamento: Label
    market_price: Price | None
    low_price: Price | None
    mid_price: Price | None
    high_price: Price | None
    moeda: Literal["USD"]
    fonte: Literal["TCGCSV"]
    chave_raw: Label


class Cambio(Record):
    data: date
    cotacao_compra: Rate
    cotacao_venda: Rate
    data_hora_cotacao: datetime
    boletim: Literal["Fechamento"]
    chave_raw: Label


class CDI(Record):
    data: date
    taxa_dia: Price
    chave_raw: Label


TYPES = {
    "i": (pa.int32(), "INTEGER"),
    "d": (pa.date32(), "DATE"),
    "t": (pa.timestamp("us"), "TIMESTAMP"),
    "f": (pa.float64(), "DOUBLE"),
    "s": (pa.string(), "VARCHAR"),
}
CONTRACT = {
    "colecao": (Colecao, "issds", "colecao", ("group_id",)),
    "produto": (Produto, "iissssss", "produto", ("product_id",)),
    "preco_diario": (Preco, "diisffffsss", "preco", ("data", "product_id", "acabamento")),
    "cambio_diario": (Cambio, "dfftss", "cambio", ("data",)),
    "cdi_diario": (CDI, "dfs", "cdi", ("data",)),
}
COLLECTION = Colecao(
    group_id=GROUP_ID, nome="SV06: Twilight Masquerade", sigla="TWM",
    data_lancamento=date(2024, 5, 24), responsavel="Matheus Tusi",
)


def parse_product(raw, day, key):
    if raw["groupId"] != GROUP_ID:
        raise ValueError("Produto de outra coleção")
    details = {item["name"]: item["value"] for item in raw.get("extendedData") or []}
    rarity, number = details.get("Rarity"), details.get("Number")
    return Produto(
        product_id=raw["productId"], group_id=raw["groupId"], nome=raw["name"],
        tipo_produto="carta" if rarity or number or details.get("Card Type") else "selado",
        raridade=rarity, numero=number, image_url=raw.get("imageUrl") or None,
        url=raw.get("url") or None,
    )


def parse_price(raw, day, key):
    return Preco(
        data=day, product_id=raw["productId"], group_id=GROUP_ID,
        acabamento=raw["subTypeName"], market_price=raw.get("marketPrice"),
        low_price=raw.get("lowPrice"), mid_price=raw.get("midPrice"),
        high_price=raw.get("highPrice"), moeda="USD", fonte="TCGCSV", chave_raw=key,
    )


def parse_ptax(raw, day, key):
    if raw["tipoBoletim"] != "Fechamento":
        return None
    stamp = datetime.fromisoformat(raw["dataHoraCotacao"])
    if stamp.date() > day:
        raise ValueError("Boletim posterior à coleta")
    return Cambio(data=stamp.date(), cotacao_compra=raw["cotacaoCompra"],
                  cotacao_venda=raw["cotacaoVenda"], data_hora_cotacao=stamp,
                  boletim=raw["tipoBoletim"], chave_raw=key)


def parse_cdi(raw, day, key):
    rate_date = datetime.strptime(raw["data"], "%d/%m/%Y").date()
    if rate_date > day:
        raise ValueError("Taxa posterior à coleta")
    return CDI(data=rate_date, taxa_dia=float(raw["valor"]), chave_raw=key)


def parquet_table(name, rows):
    model, types, _, _ = CONTRACT[name]
    schema = pa.schema(
        (field, TYPES[kind][0]) for field, kind in zip(model.model_fields, types, strict=True)
    )
    return pa.Table.from_pylist(rows, schema=schema)


def parquet_bytes(table):
    sink = pa.BufferOutputStream()
    pq.write_table(table, sink, compression="snappy")
    return sink.getvalue().to_pybytes()


def row_key(name, row):
    return tuple(row[field] for field in CONTRACT[name][3])


def raw_days(lake):
    prefix = f"raw/tcgplayer/{GROUP}/"
    partitions = defaultdict(set)
    for key in lake.keys(prefix):
        segments = key.removeprefix(prefix).split("/")
        if len(segments) == 2 and segments[0].startswith("data="):
            partitions[date.fromisoformat(segments[0].removeprefix("data="))].add(segments[1])
    return {
        day for day, files in partitions.items() if {"products.json", "prices.json"} <= files
    }


def read_silver(lake, price_counts=None):
    rows = {name: {} for name in CONTRACT}
    rows["colecao"][(GROUP_ID,)] = COLLECTION.model_dump()
    rejects = []
    complete_days = raw_days(lake)
    if not complete_days:
        raise ValueError("Nenhuma coleta completa de produtos e preços no bruto.")
    sources = [
        ("tcgplayer", "products.json", "results", "produto", parse_product),
        ("tcgplayer", "prices.json", "results", "preco_diario", parse_price),
        ("bcb_ptax", "cotacao.json", "value", "cambio_diario", parse_ptax),
        ("bcb_ptax", "historico.json", "value", "cambio_diario", parse_ptax),
        ("bcb_cdi", "cdi.json", None, "cdi_diario", parse_cdi),
    ]
    for source, filename, envelope, name, parser in sources:
        for key in sorted(lake.keys(f"raw/{source}/{GROUP}/data=")):
            leaf = key.rsplit("/", 1)[-1]
            cdi_closeout = name == "cdi_diario" and leaf.startswith("cdi-reconciliacao-") and leaf.endswith(".json")
            if leaf != filename and not cdi_closeout:
                continue
            day = date.fromisoformat(key.split("/")[-2].removeprefix("data="))
            if source == "tcgplayer" and day not in complete_days:
                LOG.warning("Par de produtos/preços incompleto em %s", day)
                continue
            document = json.loads(lake.read(key))
            source_rows = document[envelope] if envelope else document
            if name == "preco_diario" and price_counts is not None:
                price_counts[key] = len(source_rows)
            seen = set()
            for item in source_rows:
                try:
                    record = parser(item, day, key)
                    if record is None:
                        continue
                    row = record.model_dump()
                    identity = row_key(name, row)
                    if identity in seen:
                        raise ValueError("Grão repetido no arquivo de origem")
                    if name == "preco_diario" and (row["product_id"],) not in rows["produto"]:
                        raise ValueError("Produto ausente no catálogo validado")
                    seen.add(identity)
                    rows[name].setdefault(identity, row)
                except (ValidationError, KeyError, TypeError, ValueError) as exc:
                    rejects.append({"chave_raw": key, "motivo": str(exc), "registro": item})
    LOG.info("Silver: %s; quarentena: %d", {k: len(v) for k, v in rows.items()}, len(rejects))
    return {
        name: parquet_table(name, [data[key] for key in sorted(data)])
        for name, data in rows.items()
    }, rejects


def stage_silver(tables, rejects, directory):
    target = Path(directory) / "silver"
    target.mkdir(parents=True, exist_ok=True)
    files = {}
    with duckdb.connect() as db:
        for name, table in tables.items():
            path = target / f"{name}.parquet"
            pq.write_table(table, path, compression="snappy")
            description = db.execute("DESCRIBE SELECT * FROM read_parquet(?)", [str(path)]).fetchall()
            model, types, _, _ = CONTRACT[name]
            expected = list(zip(model.model_fields, (TYPES[k][1] for k in types), strict=True))
            if [(row[0], row[1]) for row in description] != expected:
                raise ValueError(f"Parquet fora do contrato: {name}")
            files[name] = path
    quarantine = Path(directory) / "quarentena.jsonl"
    quarantine.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rejects))
    return files


def publish_silver(lake, tables, rejects):
    for name, table in tables.items():
        prefix = f"silver/{name}/{GROUP}"
        _, _, basename, _ = CONTRACT[name]
        rows = table.to_pylist()
        if name == "preco_diario":
            by_day = defaultdict(list)
            for row in rows:
                by_day[row["data"]].append(row)
            batches = {f"data={day}/{basename}.parquet": batch for day, batch in by_day.items()}
        else:
            existing = [key for key in lake.keys(f"{prefix}/") if key.endswith(".parquet")]
            published = {
                row_key(name, row)
                for key in existing
                for row in pq.read_table(pa.BufferReader(lake.read(key))).to_pylist()
            }
            batch = [row for row in rows if row_key(name, row) not in published]
            if existing:
                digest = sha256(repr([row_key(name, row) for row in batch]).encode()).hexdigest()[:12]
                basename = f"{basename}-{digest}"
            batches = {f"{basename}.parquet": batch} if batch or not existing else {}
        for filename, batch in batches.items():
            key = f"{prefix}/{filename}"
            if lake.put_new(key, parquet_bytes(parquet_table(name, batch))):
                LOG.info("Silver publicada: %s", key)
    if rejects:
        payload = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rejects).encode()
        digest = sha256(payload).hexdigest()[:16]
        lake.put_new(f"quarentena/{GROUP}/erros-{digest}.jsonl", payload, "application/x-ndjson")
