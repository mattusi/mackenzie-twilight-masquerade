# Twilight Masquerade · preços de Pokémon TCG

Coleção **SV06: Twilight Masquerade** (TWM, group_id **23473**, lançamento
em **24/05/2024**). Projeto individual de Matheus Tusi para Data Collection
and Storage · Mackenzie.

O painel responde às cinco perguntas do projeto e compara cinco usos para
R$ 1.000. A gold em DuckDB lê a silver do RustFS da turma via `httpfs`.
Cada observação pode ser rastreada até a chave do JSON bruto.

## Executar localmente

Em macOS, Linux ou GitHub Codespaces, com [uv](https://docs.astral.sh/uv/)
instalado, clone o repositório e prepare o ambiente.

```sh
git clone https://github.com/mattusi/mackenzie-twilight-masquerade.git
cd mackenzie-twilight-masquerade
uv sync --locked
cp .env.example .env
```

Preencha `S3_ACCESS_KEY` e `S3_SECRET_KEY` no `.env` com as credenciais
fornecidas na página da disciplina. As outras variáveis já têm os valores
do ambiente de aula. Para abrir o painel com os dados já coletados:

```sh
PYTHONPATH=src uv run --locked python -m tcg reconstruir
PYTHONPATH=src uv run --locked streamlit run dashboard/app.py
uv run --locked pytest -q -rs
```

O rebuild gera `dados/silver/`, `dados/gold/`, a quarentena local e
`dados/lakehouse.duckdb`. Rode o primeiro comando novamente para trazer
as últimas coletas. O teste MinIO usa Testcontainers e precisa do daemon
Docker. Ele monta a imagem a partir da release oficial do MinIO e roda
automaticamente no GitHub Actions.

## Job e histórico

[Coleta diária](https://github.com/mattusi/mackenzie-twilight-masquerade/actions/workflows/coleta.yml)
às **17h27 de Brasília (20h27 UTC)** até **12/12/2026**. O TCGCSV publica
uma fotografia por dia. O job confere a data do cabeçalho HTTP, guarda
os bytes originais, repete falhas transitórias e retoma chaves faltantes.
A PTAX inclui os boletins do dia e os boletins disponíveis nos sete
dias corridos anteriores. O CDI usa uma janela de 14 dias para
capturar as taxas publicadas com atraso.

```sh
# Coleta do dia UTC após a atualização do TCGCSV e publicação das camadas
PYTHONPATH=src uv run --locked python -m tcg executar --publicar

# Rebuild e publicação de chaves inéditas, em qualquer horário
PYTHONPATH=src uv run --locked python -m tcg reconstruir --publicar
```

A primeira coleta real foi em **02/12/2026**, com 262 produtos e 408
linhas de preço. Até essa data não houve lacunas dentro da janela
observada. O período anterior a 02/12 não foi coletado. Dias que faltarem
entre observações aparecem no painel como lacunas. A supervisão fica
no histórico de execuções do job e em [evidências](docs/evidencias/).

O projeto escreve somente em `group_id=23473`. O bruto é imutável.
A silver segue os cinco Parquets do contrato da turma. A gold e o placar
são publicados em caminhos datados; o rebuild local pode ser repetido
com a série disponível. A carteira de um dia útil só é publicada quando
seu CDI estiver disponível, com exceção do dia de aporte, em que não há
juros. O painel sinaliza a estimativa pendente até a próxima coleta.

Para consultar o Parquet da gold diretamente no DuckDB, use
`read_parquet(caminho, hive_partitioning=false)`. As pastas
`group_id=23473/data=...` identificam o dono e a data do snapshot. As
colunas no arquivo registram a coleção e o dia de cada observação.

## Métodos e limites

- **Preços em BRL.** Preço USD × PTAX de venda. Um `ASOF LEFT JOIN`
  usa o fechamento mais recente até a data, inclusive em feriados.
  A gold mantém `data_ptax` e `chave_raw`.
- **Comparações.** O ranking usa carta e acabamento nos dois extremos e
  filtra preço inicial acima de US$ 1. O painel da turma usa uma janela
  comum para as coleções selecionadas. A dispersão usa retornos de dias
  consecutivos e preço inicial acima de US$ 5.
- **Carteiras.** Compra pela PTAX de venda, liquidação pela de compra,
  unidades inteiras e juros CDI sobre o caixa. O painel compara taxa
  de venda de 15% com 0% e indica dias que usaram o último preço.
- **Cobertura.** A série mede o mercado americano no período observado.
  Preços, câmbio e CDI são referências. Frete, condição da carta, IOF
  e tributos ficam fora da simulação.

## Documentação

[Especificação](specs/spec.md) · [Plano](specs/plan.md) · [Tarefas](specs/tasks.md) ·
[ADRs](docs/adr/) · [ATAM](docs/atam.md) · [Rastreabilidade](docs/rastreabilidade.md) ·
[Auditoria](docs/auditoria_final.md)

[Enunciado do projeto](https://afonsolelis.github.io/aulas_mackenzie/pages/projeto_data_collection.html) ·
[TCGCSV](https://tcgcsv.com/docs) · [Banco Central do Brasil](https://dadosabertos.bcb.gov.br/)
