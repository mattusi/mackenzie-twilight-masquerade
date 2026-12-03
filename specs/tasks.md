# Tarefas

| Tarefa | Requisitos | Verificação |
| --- | --- | --- |
| T-01 · Coletar fontes e guardar bruto | RF-01, RF-02 | Testes de retentativa, VCR e recusa de overwrite em MinIO |
| T-02 · Validar e tipar silver | RF-03 | Testes de parser, quarentena e DESCRIBE Parquet |
| T-03 · Montar fatos e dimensões | RF-04, RF-05, RNF-01 | Testes de grão, reprocessamento e PTAX em feriado |
| T-04 · Responder às cinco perguntas | RF-06, RF-07 | Testes de índices, filtros, concentração e risco |
| T-05 · Simular e publicar carteiras | RF-08, RF-12 | Testes de composição, câmbio, taxa, preenchimento e CDI; regressões do placar com datas desencontradas, CDI pendente e publicação duplicada |
| T-06 · Operar e verificar | RNF-02 | Job manual, testes no CI, clone limpo e evidências |
| T-07 · Importar e exibir histórico do TCGCSV | RF-09 | Teste de proveniência, cache e nulos, e importação real do intervalo da disciplina |
| T-08 · Validar a coleta antes de escrever e permitir replay de demonstração | RF-10 | Testes de horário, resposta velha, falha parcial e replay |
| T-09 · Bloquear publicação de lote divergente | RF-11 | Testes de reconciliação do bruto, grão e recálculo da gold |
| T-10 · Reconciliar CDI e registrar backup | RF-12, RNF-03 | Testes de janela CDI, fechamento e backup, e suíte de cobertura |
