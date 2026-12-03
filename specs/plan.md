# Plano

## C4 · contexto

```mermaid
flowchart LR
  colecionador["Colecionador · pessoa"] --> sistema["Twilight Masquerade · sistema"]
  sistema --> tcg["TCGCSV · sistema externo"]
  sistema --> bcb["Banco Central · sistema externo"]
  sistema --> rust["RustFS da turma · sistema externo"]
  colegas["Colegas · produtores externos"] -->|Silvers e carteiras| rust
```

## C4 · contêineres

```mermaid
flowchart LR
  actions["GitHub Actions · agendador"] --> cli["CLI Python · coleta e publicação"]
  cli -->|HTTPS JSON| fontes["TCGCSV e Banco Central · externos"]
  cli -->|S3| rust["RustFS da turma · bruto, silver, gold, carteiras"]
  colegas["Silvers dos colegas · externas"] --> rust
  rust -->|Parquet via httpfs| duckdb["DuckDB · esquema estrela"]
  duckdb --> ui["Streamlit · cinco perguntas e carteira"]
  ui --> pessoa["Colecionador"]
```

O job coleta o snapshot do dia e calcula as camadas derivadas. O rebuild
local parte do bruto, valida o contrato e produz Parquets e um DuckDB.
Metadados externos são lidos pelo DuckDB. O Streamlit pode reconstruir seu
banco local para ler o estado mais recente. Na publicação, `raw/`, os preços
diários (`silver/preco_diario/.../data=.../preco.parquet`) e os snapshots
diários da gold permanecem imutáveis; as tabelas derivadas cumulativas do
contrato (`colecao.parquet`, `produto.parquet`, `cambio.parquet`, `cdi.parquet`
e `gold_turma/carteira/.../carteira.parquet`) são atualizadas nas suas chaves
canônicas únicas.

## Extensão de 02/12 · arquivo do TCGCSV

Uma importação sob demanda salva os arquivos originais no cache local
e extrai somente `categoria=3 / coleção=23473`. O resultado fica em
Parquet local e ganha uma aba no mesmo Streamlit. A data da fotografia e
a origem acompanham cada observação. A coleta diária existente continua
sendo a fonte dos painéis avaliados e da carteira.

## Verificação operacional e fechamento

O coletor valida todas as respostas pendentes antes do primeiro PUT.
O portão de publicação compara o grão e os valores da gold com a
silver e registra a reconciliação dos preços brutos. O backup lê o
RustFS a partir da estação de trabalho. O fechamento pode consultar
só o CDI para liberar carteiras provisórias antes do prazo.
