"""Coleta respostas JSON originais em chaves particionadas por dia UTC."""

from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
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


def markets_and_rates(day):
    ptax_format = "%m-%d-%Y"
    cdi_format = "%d/%m/%Y"
    date_quote = f"'{day:{ptax_format}}'"
    prior = day - timedelta(days=1)
    ptax_start = day - timedelta(days=7)
    cdi_start = day - timedelta(days=14)
    return (
        ("tcgplayer", "products.json", f"{TCG}/products", None),
        ("tcgplayer", "prices.json", f"{TCG}/prices", None),
        ("bcb_ptax", "cotacao.json", f"{PTAX}/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)",
         {"@moeda": "'USD'", "@dataCotacao": date_quote, "$format": "json"}),
        ("bcb_ptax", "historico.json",
         f"{PTAX}/CotacaoMoedaPeriodo(moeda=@moeda,dataInicial=@dataInicial,dataFinalCotacao=@dataFinalCotacao)",
         {"@moeda": "'USD'", "@dataInicial": f"'{ptax_start:{ptax_format}}'",
          "@dataFinalCotacao": f"'{prior:{ptax_format}}'", "$format": "json"}),
        ("bcb_cdi", "cdi.json", CDI,
         {"formato": "json", "dataInicial": f"{cdi_start:{cdi_format}}",
          "dataFinal": f"{day:{cdi_format}}"}),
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


def collect(lake, day=None, session=None, pause=sleep):
    day = day or datetime.now(timezone.utc).date()
    own_session = session is None
    session = session or http_session()
    errors = []
    try:
        for source, filename, url, params in markets_and_rates(day):
            key = f"raw/{source}/{GROUP}/data={day}/{filename}"
            try:
                if lake.exists(key):
                    LOG.info("Bruto já disponível: %s", key)
                    continue
                pause(0.12)
                response = session.get(url, params=params, timeout=(10, 35))
                validate_response(response, source, filename, day)
                if lake.put_new(key, response.content, "application/json"):
                    LOG.info("Bruto coletado: %s", key)
                else:
                    LOG.info("Bruto já gravado em outra execução: %s", key)
            except (requests.RequestException, ValueError) as error:
                LOG.error("Coleta de %s falhou: %s", key, error)
                errors.append(key)
    finally:
        if own_session:
            session.close()
    if errors:
        raise RuntimeError(f"Coleta incompleta para {day}: {', '.join(errors)}")
