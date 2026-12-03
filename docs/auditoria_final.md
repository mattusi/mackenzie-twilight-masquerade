# Auditoria final · 02/12/2026

Conferência pelos 14 itens da Aula 08. A edição de código e a coleta
diária permanecem no histórico do repositório e do RustFS.

| # | Item | Estado | Evidência | Lacuna |
| --- | --- | --- | --- | --- |
| 1 | Artefatos SDD | Parcial | [Regras do agente](../AGENTS.md), [especificação](../specs/spec.md#L5), [plano](../specs/plan.md), [tarefas](../specs/tasks.md), [ATAM](atam.md), [ADRs](adr/), [matriz](rastreabilidade.md) e [registro](prompts.md) | A execução original foi registrada numa conversa. O formato CREATE por etapa foi redigido depois, em retrospecto |
| 2 | Coleta | Cumprido | [Coletor e preflight](../src/tcg/collect.py#L83), [teste com VCR e horário](../tests/test_collect.py), [edição agendada](../.github/workflows/coleta.yml#L4) | Primeiro disparo por horário previsto em 03/12 |
| 3 | Bruto | Cumprido | [Gravação condicional](../src/tcg/storage.py#L72), [integração MinIO](../tests/test_collect.py#L40), replay confirmado no RustFS e [listagem](evidencias/backup-2026-12-02.txt) | — |
| 4 | Silver | Cumprido | [Modelos e validação de Parquet](../src/tcg/silver.py), [teste da quarentena](../tests/test_silver.py) e [lote real verificado](evidencias/qualidade-2026-12-02.json) | — |
| 5 | Gold | Cumprido | [Esquema estrela](../src/tcg/gold.sql), [ADR 003](adr/003-modelo.md) e clone limpo com nove coleções e 50.301 preços | — |
| 6 | Reprocessamento | Cumprido | [Portão de qualidade](../src/tcg/quality.py#L12), [rebuild](../src/tcg/pipeline.py#L18) e [testes de reconciliação e retenção](../tests/test_pipeline.py) | — |
| 7 | Dashboard | Parcial | [Painéis Streamlit](../dashboard/app.py#L59) e [testes das métricas](../tests/test_gold.py) | O ranking de valorização da própria coleção aguarda uma segunda data real. A aba do arquivo histórico já está disponível |
| 8 | Testes | Cumprido | [CI](https://github.com/mattusi/mackenzie-twilight-masquerade/actions/runs/47005532013), com 25 testes de unidade e contrato, 87,47% de cobertura e um teste MinIO; [exportação da Aula 07](../aula_07_testes/evidencia_bancada.md), com 35 mutantes detectados | — |
| 9 | Rastreabilidade | Cumprido | [Matriz](rastreabilidade.md) com um registro por requisito e commits com tarefa e requisito | Atualizar os estados após a mentoria, se houver pendências |
| 10 | Ordem SDD | Cumprido | Commits `c523f35` e `af2ea0d` precedem a implementação original. `766b8ea` especifica as correções antes de `a7c6f6e`, `9928545` e `7f26985` | — |
| 11 | Segredos | Cumprido | [.gitignore](../.gitignore), ambiente local e busca dos valores das credenciais no histórico do Git. O GitHub Actions usa secrets | Repetir a conferência no fechamento |
| 12 | Lacunas da série | Cumprido | [README](../README.md) e [listagem do bruto](evidencias/backup-2026-12-02.txt). A coleta diária começou em 02/12 e há um dia completo | Registrar no README qualquer falha posterior com data e motivo |
| 13 | Câmbio | Cumprido | [ASOF JOIN](../src/tcg/gold.sql#L49), fonte BCB no [bruto](evidencias/backup-2026-12-02.txt), [teste de feriado](../tests/test_gold.py) e [reconciliação do CDI](../src/tcg/collect.py#L116) | Conferir a publicação da taxa final pelo BCB |
| 14 | Desafio da carteira | Cumprido | [Simulação e publicação](../src/tcg/portfolio.py), [ADR 004](adr/004-carteira.md) e [teste de fechamento](../tests/test_pipeline.py). O Parquet de 02/12 contém as cinco estratégias nas duas taxas | A série cresce com as novas coletas |

## Suposições

- A comparação da turma reflete as partições legíveis no momento do rebuild.
- Os preços do [arquivo anterior a 02/12](evidencias/arquivo-tcgcsv-2026-12-02.md)
  são snapshots do TCGCSV e aparecem em uma aba de extensão.
- O roteiro de [mentoria](pendencias_aula08.md) usa a última coleta disponível
  no horário do atendimento.

## Pendências em ordem de impacto

1. Conferir a coleta automática e os painéis multidiários assim que houver
   a segunda data. Por enquanto, o replay validado usa 02/12.
2. Na mentoria, demonstrar o projeto e incorporar eventuais correções à
   matriz de rastreabilidade.
3. No fechamento, atualizar a cópia local do bruto, anotar faltas de
   coleta e conferir se o CDI foi suficiente para todas as datas.
