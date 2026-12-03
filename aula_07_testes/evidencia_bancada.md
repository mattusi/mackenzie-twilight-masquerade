# Evidência da bancada da Aula 07

Gerado em 02/12/2026, 21:53:25.

Execução de recuperação em 02/12/2026 com assistência do Codex, usando
a bancada oficial e a exportação do navegador.

| Estação | Mutantes mortos | Verificação |
|---|---|---|
| 0 · Aquecimento | 1 de 1 | não se aplica |
| 1 · Contrato | 9 de 9 | não se aplica |
| 2 · Limpeza (TDD) | 7 de 7 | aprovada |
| 3 · Relógio | 5 de 5 | aprovada |
| 4 · Dublês | 7 de 7 | não se aplica |
| 5 · Lote | 6 de 6 | não se aplica |

## Estação 0 · Primeiro pytest no navegador

### test_lote.py

```python
from lote import total_de_linhas


def test_soma_as_linhas_de_tres_arquivos():
    # Arrange: três arquivos que o coletor gravou na bronze
    arquivos = [
        {"chave": "bronze/books_toscrape/pagina_01.json", "linhas": 20},
        {"chave": "bronze/books_toscrape/pagina_02.json", "linhas": 20},
        {"chave": "bronze/books_toscrape/pagina_50.json", "linhas": 20},
    ]
    # Act
    total = total_de_linhas(arquivos)
    # Assert: troque 60 por 61, rode de novo e leia o relatório do pytest
    assert total == 60


def test_lote_vazio_tem_zero_linhas():
    assert total_de_linhas([]) == 0
```


## Estação 1 · Partições e valores-limite do contrato do sensor

### test_contrato_sensor.py

```python
import pytest
from contrato_sensor import motivo_de_rejeicao

VALIDA = {'device_id': 'estufa-a-03', 'temperatura': 24.6, 'unidade': 'C', 'umidade': 61.2}


@pytest.mark.parametrize('mudanca, esperado', [
    ({}, None),
    ({'temperatura': -10}, None),
    ({'temperatura': 60}, None),
    ({'temperatura': -10.1}, 'temperatura_fora_da_faixa'),
    ({'temperatura': 60.1}, 'temperatura_fora_da_faixa'),
    ({'umidade': 0}, None),
    ({'umidade': 100}, None),
    ({'umidade': -0.1}, 'umidade_fora_da_faixa'),
    ({'umidade': 100.1}, 'umidade_fora_da_faixa'),
    ({'temperatura': 140, 'unidade': 'F'}, None),
    ({'temperatura': 14, 'unidade': 'F'}, None),
    ({'temperatura': 140.18, 'unidade': 'F'}, 'temperatura_fora_da_faixa'),
    ({'unidade': 'K'}, 'unidade_desconhecida'),
    ({'device_id': 'germinacao-01'}, None),
    ({'device_id': 'estufa-d-03'}, 'sensor_invalido'),
    ({'device_id': 'iot-7'}, 'sensor_invalido'),
    ({'extra': 1}, 'campo_desconhecido'),
])
def test_particoes_e_limites(mudanca, esperado):
    assert motivo_de_rejeicao({**VALIDA, **mudanca}) == esperado


def test_campo_obrigatorio_ausente():
    dados = VALIDA.copy()
    dados.pop('umidade')
    assert motivo_de_rejeicao(dados) == 'campo_ausente'


def test_sensor_exige_dois_algarismos():
    assert motivo_de_rejeicao({**VALIDA, 'device_id': 'estufa-a-031'}) == 'sensor_invalido'
```


## Estação 2 · TDD na limpeza dos campos de livros

### limpeza_livros.py

```python
import re
from decimal import Decimal

_PRECO = re.compile(r'(?:Â)?£\s*(\d+\.\d{2})')
_ESTOQUE = re.compile(r'In stock \((\d+) available\)')
_NOTAS = {'One': 1, 'Two': 2, 'Three': 3, 'Four': 4, 'Five': 5}


def preco_em_libras(texto: str) -> Decimal:
    achado = _PRECO.fullmatch(texto.strip())
    if not achado:
        raise ValueError(f'preço inválido: {texto!r}')
    return Decimal(achado.group(1))


def unidades_em_estoque(texto: str) -> int:
    texto = texto.strip()
    if texto == 'Out of stock':
        return 0
    achado = _ESTOQUE.fullmatch(texto)
    if not achado:
        raise ValueError(f'estoque inválido: {texto!r}')
    return int(achado.group(1))


def nota_em_estrelas(texto: str) -> int:
    texto = texto.strip()
    if texto not in _NOTAS:
        raise ValueError(f'nota desconhecida: {texto!r}')
    return _NOTAS[texto]
```

### test_limpeza_livros.py

```python
from decimal import Decimal
import pytest
from limpeza_livros import nota_em_estrelas, preco_em_libras, unidades_em_estoque


@pytest.mark.parametrize('texto', ['£51.77', 'Â£51.77', '  £51.77  '])
def test_preco_real_vira_decimal(texto):
    preco = preco_em_libras(texto)
    assert type(preco) is Decimal
    assert preco == Decimal('51.77')


@pytest.mark.parametrize('texto', ['51.77', ''])
def test_preco_fora_do_formato(texto):
    with pytest.raises(ValueError):
        preco_em_libras(texto)


@pytest.mark.parametrize('texto, unidades', [('In stock (22 available)', 22), ('Out of stock', 0)])
def test_estoque(texto, unidades):
    assert unidades_em_estoque(texto) == unidades


def test_estoque_invalido():
    with pytest.raises(ValueError):
        unidades_em_estoque('Unknown')


@pytest.mark.parametrize('texto, estrelas', zip(['One', 'Two', 'Three', 'Four', 'Five'], range(1, 6)))
def test_notas(texto, estrelas):
    assert nota_em_estrelas(texto) == estrelas


def test_nota_desconhecida():
    with pytest.raises(ValueError):
        nota_em_estrelas('Six')


def test_preco_exige_dois_centavos():
    with pytest.raises(ValueError):
        preco_em_libras('£51.7')
```


## Estação 3 · Relógio injetado na PTAX vigente

### ptax_vigente.py

```python
from datetime import date
from decimal import Decimal

BOLETINS = {
    date(2026, 11, 13): Decimal('5.6518'),
    date(2026, 11, 16): Decimal('5.7324'),
    date(2026, 11, 17): Decimal('5.7851'),
    date(2026, 11, 18): Decimal('5.8102'),
    date(2026, 11, 19): Decimal('5.8889'),
    date(2026, 11, 23): Decimal('5.9708'),
    date(2026, 11, 24): Decimal('5.8573'),
}


class SemCotacao(LookupError):
    pass


def cotacao_vigente(boletins, hoje):
    dia = max((dia for dia in boletins if 0 <= (hoje - dia).days <= 5), default=None)
    if dia is None:
        raise SemCotacao(f'sem cotação vigente em {hoje}')
    return dia, boletins[dia]
```

### test_ptax_vigente.py

```python
from datetime import date
from decimal import Decimal
import pytest
from ptax_vigente import BOLETINS, SemCotacao, cotacao_vigente


@pytest.mark.parametrize('dia, origem, valor', [
    (19, 19, '5.8889'),
    (20, 19, '5.8889'),
    (22, 19, '5.8889'),
    (24, 24, '5.8573'),
    (29, 24, '5.8573'),
])
def test_usa_o_boletim_vigente(dia, origem, valor):
    assert cotacao_vigente(BOLETINS, date(2026, 11, dia)) == (date(2026, 11, origem), Decimal(valor))


@pytest.mark.parametrize('dia', [12, 30])
def test_rejeita_cotacao_futura_ou_fora_da_janela(dia):
    with pytest.raises(SemCotacao):
        cotacao_vigente(BOLETINS, date(2026, 11, dia))


def test_dia_e_obrigatorio_e_boletim_pode_ser_injetado():
    with pytest.raises(TypeError):
        cotacao_vigente(BOLETINS)
    dia = date(2026, 11, 19)
    assert cotacao_vigente({dia: Decimal('4.1234')}, dia) == (dia, Decimal('4.1234'))
```


## Estação 4 · Stub e spy no coletor da PTAX

### test_coletor_ptax.py

```python
import json
from datetime import date
from decimal import Decimal
from pathlib import Path
import pytest
from coletor_ptax import ErroColeta, coletar

BOLETIM = json.loads((Path(__file__).parent / 'boletim_ptax.json').read_text())
INICIO, FIM = date(2026, 11, 13), date(2026, 11, 24)


class Espiao:
    def __init__(self, *respostas):
        self.respostas = iter(respostas)
        self.urls = []

    def __call__(self, url):
        self.urls.append(url)
        return next(self.respostas)


def test_boletins_exatos_e_url_do_bcb():
    http = Espiao((200, BOLETIM))
    espera = []
    cotacoes = coletar(http, INICIO, FIM, esperar=espera.append)
    assert len(cotacoes) == 7
    dia = next(c for c in cotacoes if c['data'] == date(2026, 11, 19))
    assert type(dia['venda']) is Decimal
    assert type(dia['compra']) is Decimal
    assert dia['venda'] == Decimal('5.8889')
    assert http.urls[0].endswith("?@dataInicial='11-13-2026'&@dataFinalCotacao='11-24-2026'&$format=json")
    assert espera == []


def test_feriado_sem_cotacoes():
    http = Espiao((200, {'value': []}))
    assert coletar(http, INICIO, FIM, esperar=lambda s: None) == []


def test_503_seguido_de_sucesso():
    http = Espiao((503, {}), (200, BOLETIM))
    espera = []
    assert len(coletar(http, INICIO, FIM, esperar=espera.append)) == 7
    assert len(http.urls) == 2 and espera == [1]


@pytest.mark.parametrize('status, chamadas, atrasos', [(404, 1, []), (503, 3, [1, 2])])
def test_falha_definitiva_e_politica_de_repeticao(status, chamadas, atrasos):
    http = Espiao(*[(status, {})] * chamadas)
    espera = []
    with pytest.raises(ErroColeta, match=str(status)):
        coletar(http, INICIO, FIM, esperar=espera.append)
    assert len(http.urls) == chamadas
    assert espera == atrasos
```


## Estação 5 · Testes sobre o dado antes de publicar a gold

### test_qualidade_lote.py

```python
import json
from decimal import Decimal, ROUND_HALF_EVEN
from pathlib import Path
import pytest
from pipeline_livros import processar

BRONZE = json.loads((Path(__file__).parent / 'lote_bronze.json').read_text())


@pytest.fixture
def lote():
    return processar(BRONZE)


def test_upc_unico_na_silver(lote):
    upcs = [item['upc'] for item in lote['silver']]
    assert len(upcs) == len(set(upcs))


def test_reconcilia_todas_as_linhas(lote):
    assert tuple(len(lote[parte]) for parte in ('silver', 'quarentena', 'duplicadas')) == (18, 2, 2)
    assert len(BRONZE) == sum(len(lote[parte]) for parte in ('silver', 'quarentena', 'duplicadas'))


def test_quarentena_tem_motivo_e_origem(lote):
    for rejeitada in lote['quarentena']:
        assert rejeitada['motivo'].strip()
        assert BRONZE[rejeitada['posicao']]['upc'] == rejeitada['upc']


def test_categoria_sem_espacos_externos(lote):
    assert all(s['categoria'] == s['categoria'].strip() for s in lote['silver'])
    assert all(categoria == categoria.strip() for categoria in lote['gold'])


def test_gold_recalculada_da_silver(lote):
    categorias = {livro['categoria'] for livro in lote['silver']}
    assert set(lote['gold']) == categorias
    for categoria in categorias:
        livros = [livro for livro in lote['silver'] if livro['categoria'] == categoria]
        media = sum(livro['preco_gbp'] for livro in livros) / len(livros)
        assert lote['gold'][categoria] == {
            'livros': len(livros),
            'preco_medio_gbp': media.quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN),
            'estoque_total': sum(livro['estoque'] for livro in livros),
        }
```

## Aplicação ao projeto final

- Unidade e contrato: tratamento de valores nulos, verificação de data e
  retentativa, com reprodução local do TCGCSV por VCR.
- Integração: MinIO em Testcontainers em job separado do GitHub Actions.
- Qualidade do lote: verificação de grão, reconciliação de preços e recálculo
  da gold antes da publicação.
- Execução pendente: registrar a primeira coleta agendada de 03/12 e
  confirmar o comportamento do collector e do dashboard com a segunda data real.
