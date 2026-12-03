from contextlib import closing
from datetime import date
from pathlib import Path

from botocore.exceptions import ClientError
import pytest
from urllib3.exceptions import ResponseError
import vcr

from tcg.collect import TCG, http_session, validate_response
from tcg.storage import Lake


def test_replay_tcgcsv_produto_preco_e_data():
    """Cassete reduzido a um produto do bruto verificado de 02/12."""
    fixture = Path(__file__).parent / "fixtures" / "tcgcsv.yaml"
    day = date(2026, 12, 2)
    with vcr.use_cassette(str(fixture), record_mode="none"), http_session() as session:
        product = session.get(f"{TCG}/products")
        price = session.get(f"{TCG}/prices")
        validate_response(product, "tcgplayer", "products.json", day)
        validate_response(price, "tcgplayer", "prices.json", day)
        assert product.json()["results"][0]["productId"] == price.json()["results"][0]["productId"]
        assert product.request.headers["User-Agent"] == "mackenzie-tcg-twm/1.0"
        with pytest.raises(ValueError, match="ainda não publicou"):
            validate_response(price, "tcgplayer", "prices.json", date(2026, 12, 3))


def test_retenta_erro_transitorio_com_espera_crescente():
    with http_session() as session:
        retry = session.get_adapter(TCG).max_retries
        assert retry.is_retry("GET", 503)
        first = retry.increment("GET", TCG, error=ResponseError())
        second = first.increment("GET", TCG, error=ResponseError())
        third = second.increment("GET", TCG, error=ResponseError())
        assert third.get_backoff_time() > second.get_backoff_time() > first.get_backoff_time()


@pytest.mark.docker
def test_minio_recusa_sobrescrita_e_condicao_de_corrida(monkeypatch):
    import docker
    from testcontainers.core.container import DockerContainer
    from testcontainers.core.wait_strategies import HttpWaitStrategy

    try:
        with closing(docker.from_env()) as runtime:
            runtime.ping()
    except (docker.errors.DockerException, OSError):
        pytest.skip("Daemon Docker indisponível")
    image = "twm-minio-test:2025-10-15"
    with closing(docker.from_env()) as runtime:
        runtime.images.build(path=str(Path(__file__).parent), dockerfile="minio.Dockerfile",
                             tag=image, rm=True)
    access, secret = "admin", "minio-test-local"
    container = (
        DockerContainer(image)
        .with_env("MINIO_ROOT_USER", access)
        .with_env("MINIO_ROOT_PASSWORD", secret)
        .with_exposed_ports(9000)
        .with_command("server /data")
        .waiting_for(HttpWaitStrategy(9000, "/minio/health/live"))
    )
    with container as minio:
        port = minio.get_exposed_port(9000)
        lake = Lake(f"http://{minio.get_container_host_ip()}:{port}", access, secret, "us-east-1", "tcg")
        lake.s3.create_bucket(Bucket=lake.bucket)
        key = "raw/tcgplayer/group_id=23473/data=2026-12-02/prices.json"
        assert lake.put_new(key, b"original")
        assert not lake.put_new(key, b"alterado")
        with monkeypatch.context() as race:
            race.setattr(lake, "exists", lambda _: False)
            assert not lake.put_new(key, b"alterado")
        assert lake.read(key) == b"original"
        with pytest.raises(ValueError, match="fora da partição"):
            lake.put_new(key.replace("23473", "99999"), b"x")
        with pytest.raises(ClientError):
            lake.s3.put_object(Bucket=lake.bucket, Key=key, Body=b"x", IfNoneMatch="*")


class MemoryRaw:
    def __init__(self):
        self.objects = {}

    def exists(self, key):
        return key in self.objects

    def put_new(self, key, body, content_type):
        if key in self.objects:
            return False
        self.objects[key] = body
        return True


def test_coletor_valida_lote_e_replay_usando_vcr(monkeypatch):
    from datetime import datetime, timezone
    import json

    import requests

    from tcg.collect import CDI, collect, reconcile_cdi

    fixture = Path(__file__).parent / "fixtures" / "tcgcsv.yaml"
    lake = MemoryRaw()
    calls = []
    now = datetime(2026, 12, 2, 20, 30, tzinfo=timezone.utc)
    with http_session() as session:
        original_get = session.get

        def get(url, **options):
            calls.append(url)
            if url.startswith(TCG):
                return original_get(url, **options)
            response = requests.Response()
            response.status_code = 200
            response._content = json.dumps([] if url == CDI else {"value": []}).encode()
            return response

        monkeypatch.setattr(session, "get", get)
        with vcr.use_cassette(str(fixture), record_mode="none"):
            collect(lake, session=session, pause=lambda _: None, now=now)
        assert len(lake.objects) == 5
        assert calls[:2] == [f"{TCG}/prices", f"{TCG}/products"]
        calls.clear()
        collect(lake, day=now.date(), session=session, now=now, replay=True)
        assert not calls and len(lake.objects) == 5
        reconcile_cdi(lake, day=now.date(), session=session)
        reconcile_cdi(lake, day=now.date(), session=session)
        assert calls == [CDI, CDI]
        assert len(lake.objects) == 6
        assert any("cdi-reconciliacao-" in key for key in lake.objects)


@pytest.mark.parametrize("hour,replay,blocked", [
    (9, False, "20h UTC"), (21, True, "coleta completa"), (21, False, "ainda não publicou"),
])
def test_coletor_nao_grava_antes_da_fonte(hour, replay, blocked):
    from datetime import datetime, timezone

    import requests

    from tcg.collect import collect

    class EarlierSnapshot:
        def get(self, url, **options):
            response = requests.Response()
            response.status_code = 200
            response.headers["Last-Modified"] = "Wed, 02 Dec 2026 20:03:25 GMT"
            response._content = b'{"success": true, "results": [{"productId": 1}]}'
            return response

    lake = MemoryRaw()
    now = datetime(2026, 12, 3, hour, tzinfo=timezone.utc)
    with pytest.raises(RuntimeError, match=blocked):
        collect(lake, session=EarlierSnapshot(), pause=lambda _: None, now=now, replay=replay)
    assert not lake.objects


def test_put_derived_bloqueia_raw_e_outra_colecao():
    written = []

    class StubS3:
        def put_object(self, **kwargs):
            written.append((kwargs["Bucket"], kwargs["Key"], kwargs["Body"]))

    lake = object.__new__(Lake)
    lake.bucket = "tcg"
    lake.s3 = StubS3()
    with pytest.raises(ValueError, match="camadas derivadas"):
        lake.put_derived("raw/tcgplayer/group_id=23473/data=2026-12-02/prices.json", b"x")
    with pytest.raises(ValueError, match="fora da partição"):
        lake.put_derived("silver/cambio_diario/group_id=99999/cambio.parquet", b"x")
    assert lake.put_derived("silver/cambio_diario/group_id=23473/cambio.parquet", b"ok1")
    assert lake.put_derived("gold_turma/carteira/group_id=23473/carteira.parquet", b"ok2")
    assert written == [
        ("tcg", "silver/cambio_diario/group_id=23473/cambio.parquet", b"ok1"),
        ("tcg", "gold_turma/carteira/group_id=23473/carteira.parquet", b"ok2"),
    ]
