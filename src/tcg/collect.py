"""Coleta respostas JSON originais em chaves particionadas por dia UTC."""

from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from hashlib import sha256
import logging
from time import sleep

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from tcg.storage import GROUP, GROUP_ID

LOG = logging.getLogger(__name__)
TCG = f"https://tcgcsv.com/tcgplayer/3/{GROUP_ID}"
PTAX = "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata"
CDI = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados"


def http_session():
    session = requests.Session()
    session.headers["User-Agent"] = "mackenzie-tcg-twm/1.0"
    retry = Retry(
        total=4, backoff_factor=1, backoff_jitter=0.2,
        status_forcelist=(429, 500, 502, 503, 504), allowed_methods={"GET"},
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session



def cdi_request(day):
    cdi_format = "%d/%m/%Y"
    start = day - timedelta(days=14)
    return ("bcb_cdi", "cdi.json", CDI, {
        "formato": "json", "dataInicial": f"{start:{cdi_format}}", "dataFinal": f"{day:{cdi_format}}",
    })


def markets_and_rates(day):
    ptax_format = "%m-%d-%Y"
    date_quote = f"'{day:{ptax_format}}'"
    prior = day - timedelta(days=1)
    ptax_start = day - timedelta(days=7)
    return (
        ("tcgplayer", "prices.json", f"{TCG}/prices", None),
        ("tcgplayer", "products.json", f"{TCG}/products", None),
        ("bcb_ptax", "cotacao.json", f"{PTAX}/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)",
         {"@moeda": "'USD'", "@dataCotacao": date_quote, "$format": "json"}),
        ("bcb_ptax", "historico.json",
         f"{PTAX}/CotacaoMoedaPeriodo(moeda=@moeda,dataInicial=@dataInicial,dataFinalCotacao=@dataFinalCotacao)",
         {"@moeda": "'USD'", "@dataInicial": f"'{ptax_start:{ptax_format}}'",
          "@dataFinalCotacao": f"'{prior:{ptax_format}}'", "$format": "json"}),
        cdi_request(day),
    )


def validate_response(response, source, filename, day):
    response.raise_for_status()
    payload = response.json()
    if source == "tcgplayer":
        if not payload.get("success") or not payload.get("results"):
            raise ValueError("TCGCSV retornou um lote vazio ou inválido")
        if filename == "prices.json":
            modified = response.headers.get("Last-Modified")
            if not modified or parsedate_to_datetime(modified).date() != day:
                raise ValueError(f"TCGCSV ainda não publicou preços de {day}")
    elif source == "bcb_ptax" and not isinstance(payload.get("value"), list):
        raise ValueError("Formato PTAX inválido")
    elif source == "bcb_cdi" and not isinstance(payload, list):
        raise ValueError("Formato CDI inválido")


def fetch_response(session, request, day):
    source, filename, url, params = request
    response = session.get(url, params=params, timeout=(10, 35))
    validate_response(response, source, filename, day)
    return response.content


def collect(lake, day=None, session=None, pause=sleep, *, now=None, replay=False):
    now = now or datetime.now(timezone.utc)
    day = day or now.date()
    pending = {}
    for request in markets_and_rates(day):
        source, filename, _, _ = request
        key = f"raw/{source}/{GROUP}/data={day}/{filename}"
        if lake.exists(key):
            LOG.info("Bruto já disponível: %s", key)
        else:
            pending[key] = request
    if not pending:
        return
    if replay or day != now.date():
        raise RuntimeError(f"Não há uma coleta completa para repetir em {day}.")
    if now.hour < 20:
        raise RuntimeError("A coleta do dia começa após as 20h UTC.")

    staged = {}
    with (nullcontext(session) if session is not None else http_session()) as client:
        for key, request in pending.items():
            try:
                pause(0.12)
                staged[key] = fetch_response(client, request, day)
            except (requests.RequestException, ValueError) as error:
                raise RuntimeError(f"Coleta incompleta para {day} em {key}: {error}") from error
    for key, payload in staged.items():
        if lake.put_new(key, payload, "application/json"):
            LOG.info("Bruto coletado: %s", key)
        else:
            LOG.info("Bruto já gravado em outra execução: %s", key)


def reconcile_cdi(lake, day=None, session=None):
    day = day or datetime.now(timezone.utc).date()
    with (nullcontext(session) if session is not None else http_session()) as client:
        payload = fetch_response(client, cdi_request(day), day)
    digest = sha256(payload).hexdigest()[:16]
    key = f"raw/bcb_cdi/{GROUP}/data={day}/cdi-reconciliacao-{digest}.json"
    if lake.put_new(key, payload, "application/json"):
        LOG.info("Janela de CDI reconciliada: %s", key)
    else:
        LOG.info("Janela de CDI já disponível: %s", key)
