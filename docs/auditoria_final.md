# Auditoria final · 02/12/2026

Conferência independente pelos 14 itens da Aula 08 após correção dos defeitos
identificados na auditoria (`Fechamento PTAX`, prioridade local no `gold.sql`,
benchmarks de taxa zero no placar da turma, chaves canônicas derivadas e
documentação SDD/rastreabilidade). A revisão posterior confirmou a proveniência da
PTAX publicada e verificou o placar com datas em comum e CDI pendente.

| # | Item | Estado | Evidência | Lacuna |
| --- | --- | --- | --- | --- |
| 1 | Artefatos SDD | Parcial | [AGENTS.md](../AGENTS.md#L1), [persona](00_persona.md), [objetivos](01_objetivos_negocio.md), [spec](../specs/spec.md#L5), [plano](../specs/plan.md#L5), [tarefas](../specs/tasks.md), [ATAM](atam.md#L23), [ADRs](adr/), [matriz](rastreabilidade.md), [dúvidas](pendencias_aula08.md#L47) e [prompts](prompts.md) | A construção inicial foi feita numa única conversa e os blocos CREATE originais foram redigidos em retrospecto |
| 2 | Coleta | Cumprido | [http_session e collect](../src/tcg/collect.py#L22), [coleta.yml](../.github/workflows/coleta.yml#L4) (janela de retentativa ampliada para `0 120 300` s) e `tests/test_collect.py` | Primeiro disparo agendado sem registro; lote de 03/12 recuperado manualmente |
| 3 | Bruto | Cumprido | [`put_new` e `put_derived`](../src/tcg/storage.py#L72), [teste MinIO](../tests/test_collect.py#L39), [teste `put_derived`](../tests/test_collect.py#L158) e [manifesto](evidencias/backup-2026-12-02.txt) | — |
| 4 | Silver | Cumprido | [Modelos e `parse_ptax`](../src/tcg/silver.py#L32), [`publish_silver`](../src/tcg/silver.py#L240), `DESCRIBE` dos 5 Parquets no RustFS (`cambio.parquet` com 6 datas incluindo `2026-12-02`) e `tests/test_silver.py` | — |
| 5 | Gold | Cumprido | [Esquema estrela](../src/tcg/gold.sql#L1), [prioridade local em `fato_cambio_diario`](../src/tcg/gold.sql#L33), [ADR 003](adr/003-modelo.md) e rebuild local com 9 coleções e 50.301 preços | — |
| 6 | Reprocessamento | Cumprido | [`rebuild`](../src/tcg/pipeline.py#L18), [`validate_batch`](../src/tcg/quality.py#L12) e `tests/test_pipeline.py` (reconciliação, portão e reexecução sem duplicata) | — |
| 7 | Dashboard | Cumprido | [Painéis Streamlit](../dashboard/app.py#L59), [aviso de 0 unidades](../dashboard/app.py#L211), [`class_score`](../src/tcg/analytics.py#L181) e verificação `AppTest` (0 exceções em BRL/USD, Turma e taxas 15%/0%) | Q1 verificado em BRL e USD com 65 combinações de carta e acabamento em 02–03/12 |
| 8 | Testes | Cumprido | `uv run --locked pytest -q -m 'not docker' --cov=src --cov-fail-under=80` (30 aprovados, 87,85% de cobertura), 1 teste de integração MinIO em job separado ([testes.yml](../.github/workflows/testes.yml#L19)) e [bancada Aula 07](../aula_07_testes/evidencia_bancada.md) | — |
| 9 | Rastreabilidade | Cumprido | [Matriz](rastreabilidade.md) com os 15 requisitos (ID + texto), todos os 31 testes coletados por `pytest --collect-only -q`, zero módulos de `src/` sem vínculo e as três listas obrigatórias da §11.2 | Confirmar uma execução automática para concluir `RNF-02` |
| 10 | Ordem SDD | Cumprido | Commits `c523f35` e `af2ea0d` precedem o código original; `a517353` precede `fbc013d`; `766b8ea` precede `a7c6f6e`, `9928545` e `7f26985`; `7425f2f` especifica a janela do placar antes da implementação em `0600941` | — |
| 11 | Segredos | Cumprido | [.gitignore](../.gitignore), `git ls-files` sem `.env` e varredura de `git log -p --all` com 0 ocorrências de chaves/senhas | Repetir a varredura antes do envio final em 12/12 |
| 12 | Lacunas da série | Cumprido | [README](../README.md#L60) declara início em 02/12/2026 e ausência de coleta diária no bruto entre 24/10 e 01/12 | Registrar qualquer falha futura com data e motivo |
| 13 | Câmbio | Cumprido | [`parse_ptax`](../src/tcg/silver.py#L122), [`ASOF LEFT JOIN`](../src/tcg/gold.sql#L54), `silver/cambio_diario/group_id=23473/cambio.parquet` publicado no RustFS com `2026-12-02` (`5.5906` / `5.5912`) e `tests/test_gold.py::test_asof_fim_de_semana_feriado_e_dia_util`. No snapshot gold de 02/12, `chave_raw_ptax` foi corrigida e conferida por leitura no RustFS: aponta para `raw/bcb_ptax/group_id=23473/data=2026-12-02/cotacao.json` | — |
| 14 | Desafio da carteira | Cumprido | [`publish_portfolio`](../src/tcg/portfolio.py#L149), [`class_score`](../src/tcg/analytics.py#L181) (testes de datas finalizadas em comum, taxa zero e duplicatas), `gold_turma/carteira/group_id=23473/carteira.parquet` verificado por `DESCRIBE` no RustFS (10 linhas em 02/12), [ADR 004](adr/004-carteira.md) e `tests/test_portfolio.py` | — |

## Correções verificadas no RustFS

- A linha de câmbio de 02/12 no snapshot gold publicado foi corrigida para
  apontar para o JSON de PTAX de TWM. As duas cotações mantiveram seus
  valores de 5,5906 e 5,5912. As demais linhas mantiveram seus valores.
- O RustFS retornou `AccessDenied` ao tentar excluir o Parquet datado da
  carteira. Com autorização do aluno, o arquivo foi substituído por um
  Parquet vazio do mesmo esquema após a conferência das dez linhas no
  canônico. A leitura do prefixo com DuckDB confirmou **10 linhas e 10
  chaves únicas** (data, coleção, estratégia e taxa). O canônico foi
  conferido byte a byte após o ajuste.
- O backup dos cinco objetos brutos foi atualizado e as cópias dos dois
  Parquets anteriores à correção foram guardadas fora do repositório.

## Verificação de 03/12

- O GitHub Actions não registrou o disparo agendado de 17h27 BRT. A
  recuperação manual usou o JSON servido pelo TCGCSV com `Last-Modified`
  de 03/12 às 20h03 UTC. Os cinco objetos brutos de TWM foram validados
  antes da gravação e o backup passou a conter dez objetos.
- A silver recebeu 408 preços em 03/12 (816 nas duas datas, sem
  quarentena). A partição de preços e os seis Parquets gold de 03/12
  foram gravados em novas chaves e conferidos por leitura no RustFS.
- O dashboard abriu em BRL e USD com 65 combinações elegíveis no Q1.
  Greninja ex Holofoil passou de US$ 233,32 (R$ 1.304,54) para US$ 235,54
  (R$ 1.320,56), com PTAX de venda de 5,6065 em 03/12. Os 30 testes
  locais passaram com 87,85% de cobertura.
- A resposta oficial do CDI continha dados até 02/12. A carteira de 03/12
  aparece como provisória no dashboard local. A atualização manual das
  tabelas canônicas compartilhadas depende de autorização do aluno.

## Pendências em ordem de impacto

1. **Confirmar a agenda:** verificar o próximo disparo no GitHub Actions e a publicação após a chegada do CDI de 03/12.
2. **Mentoria em 05/12:** demonstrar os três passos de [pendencias_aula08.md](pendencias_aula08.md) e alinhar as dúvidas registradas (0 unidades em `selado`/`cesta_raras` e CDI de 11/12 no sábado 12/12).
3. **Fechamento em 12/12:** atualizar o backup local do bruto, declarar eventuais lacunas no README, repetir a busca de segredos e atualizar esta auditoria e a matriz.

## Suposições

- A comparação da turma reflete as partições legíveis no RustFS no momento do rebuild.
- Os preços do [arquivo anterior a 02/12](evidencias/arquivo-tcgcsv-2026-12-02.md) permanecem isolados em Parquet local na aba de extensão, sem alterar silver, gold ou carteiras.
- A republicação das chaves derivadas canônicas (`cambio.parquet`, `carteira.parquet`) e o envio ao GitHub foram executados após autorização explícita do aluno em 02/12/2026.
