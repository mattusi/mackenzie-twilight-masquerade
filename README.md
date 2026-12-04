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
às **20h27 de Brasília (23h27 UTC)** até **12/12/2026**. O TCGCSV publica
uma fotografia por dia. O job confere a data do cabeçalho HTTP, guarda
os bytes originais, repete falhas transitórias e retoma chaves faltantes.
O lote pendente é validado por inteiro antes da primeira escrita. A
publicação das camadas derivadas depende da reconciliação das linhas de
preço, da unicidade do grão e do recálculo dos valores da gold.
A PTAX inclui os boletins do dia e os boletins disponíveis nos sete
dias corridos anteriores. O CDI usa uma janela de 14 dias para
capturar as taxas publicadas com atraso.

```sh
# Coleta do dia UTC após a atualização do TCGCSV e publicação das camadas
PYTHONPATH=src uv run --locked python -m tcg executar --publicar

# Rebuild local a partir do bruto disponível, em qualquer horário
PYTHONPATH=src uv run --locked python -m tcg reconstruir
```

A coleta diária começou em **02/12/2026** (início tardio em relação a 24/10;
não há coletas diárias no bruto entre **24/10/2026 e 01/12/2026**, período
consultável apenas na aba local de arquivo histórico do TCGCSV), com 262
produtos e 408 linhas de preço. Dias que faltarem entre coletas aparecem no
painel como lacunas e são declarados aqui com data e motivo. A supervisão fica
no histórico de execuções do job e em [evidências](docs/evidencias/). Em 03/12,
o snapshot foi [recuperado manualmente](docs/auditoria_final.md#verificação-de-0312)
após a ausência do disparo agendado.

O projeto escreve somente em `group_id=23473`. O bruto (`raw/`), os preços
diários (`silver/preco_diario/group_id=23473/data=.../preco.parquet`) e os
snapshots datados da gold são imutáveis (`put_new`). As tabelas derivadas
cumulativas do contrato (`colecao.parquet`, `produto.parquet`, `cambio.parquet`,
`cdi.parquet` e `gold_turma/carteira/group_id=23473/carteira.parquet`) são
reconstruídas a partir do bruto e atualizadas nas chaves canônicas (`put_derived`).
Para ler a carteira publicada de TWM, use o caminho exato
`gold_turma/carteira/group_id=23473/carteira.parquet`.
Em comandos manuais, a publicação com `--publicar` pode substituir esses
arquivos canônicos e exige autorização do aluno (ver [AGENTS.md](AGENTS.md)).
A carteira de um dia útil só é publicada quando seu CDI estiver disponível, com
exceção do dia de aporte, em que não há juros. O painel sinaliza a estimativa
pendente até a próxima coleta. Em 12/12 às **22h15 de Brasília**, o Actions
consulta somente o CDI e publica as carteiras que puderem ser finalizadas. O
log lista as datas ainda provisórias caso o Banco Central não tenha divulgado
a taxa.

Para consultar o Parquet da gold diretamente no DuckDB, use
`read_parquet(caminho, hive_partitioning=false)`. As pastas
`group_id=23473/data=...` identificam o dono e a data do snapshot. As
colunas no arquivo registram a coleção e o dia de cada observação.

## Arquivo histórico do TCGCSV

A aba **Arquivo TCGCSV** apresenta os preços históricos em USD, por
produto e acabamento. A importação recupera as datas do arquivo publicadas
pelo TCGCSV de **24/10/2026 a 01/12/2026**. O repositório inclui 39 dias
e 15.923 observações de TWM em [Parquet](historico/arquivo_tcgcsv.parquet).
Os painéis avaliados e a carteira usam a série coletada pelo job a partir
de 02/12.

Com 7-Zip (`7z` ou `7zz`) ou `bsdtar` disponível no terminal:

```sh
PYTHONPATH=src uv run --locked python -m tcg importar-arquivo
```

O comando gera `dados/arquivo_tcgcsv.parquet`, que tem prioridade sobre
a cópia do repositório no painel. A importação reutiliza cada download no cache
`~/.local/share/mackenzie-twm/arquivo-tcgcsv/`. É possível selecionar outro
intervalo pré-coleta com `--inicio AAAA-MM-DD --fim AAAA-MM-DD`. Cada
observação conserva a URL do snapshot, o caminho da coleção no arquivo e
o SHA-256 do .7z. [Arquivo histórico do TCGCSV](https://tcgcsv.com/faq#are-there-any-past-prices-available) ·
[Regras de uso](https://tcgcsv.com/docs#usage-guidelines)

## Mentoria e fechamento

```sh
# Confira uma data que já tenha todas as fontes no bruto
PYTHONPATH=src uv run --locked python -m tcg coletar --dia 2026-12-02

# Atualize o backup externo e a listagem com SHA-256
PYTHONPATH=src uv run --locked python -m tcg backup

# Teste a suíte de unidade e contrato com o mesmo piso do CI
uv run --locked pytest -q -m 'not docker' --cov=src --cov-fail-under=80
```

O backup fica em `~/.local/share/mackenzie-twm/backup_raw/`. O arquivo
`rustfs.txt` nessa pasta registra as chaves copiadas. O rebuild gera
`dados/qualidade.json` com o resultado da validação do lote. Use o
[roteiro da mentoria](docs/pendencias_aula08.md) para percorrer uma
observação do dashboard até o bruto.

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
  O placar da turma compara cada par de estratégias nas suas datas
  finalizadas em comum.
- **Cobertura.** A série mede o mercado americano no período observado.
  Preços, câmbio e CDI são referências. Frete, condição da carta, IOF
  e tributos ficam fora da simulação.

## Documentação

[Especificação](specs/spec.md) · [Plano](specs/plan.md) · [Tarefas](specs/tasks.md) ·
[ADRs](docs/adr/) · [ATAM](docs/atam.md) · [Rastreabilidade](docs/rastreabilidade.md) ·
[Auditoria](docs/auditoria_final.md) · [Registro CREATE](docs/prompts.md) · [Evidência da Aula 07](aula_07_testes/evidencia_bancada.md)

[Enunciado do projeto](https://afonsolelis.github.io/aulas_mackenzie/pages/projeto_data_collection.html) ·
[TCGCSV](https://tcgcsv.com/docs) · [Banco Central do Brasil](https://dadosabertos.bcb.gov.br/)
