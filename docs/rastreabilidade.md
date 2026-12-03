# Rastreabilidade

| Requisito | Objetivo | Decisão | Componente | Evidência | Estado | Razão |
| --- | --- | --- | --- | --- | --- | --- |
| RF-01 | OBJ-01 | ADR 001 | `src/tcg/collect.py` | `tests/test_collect.py`, [coleta em Actions](https://github.com/mattusi/mackenzie-twilight-masquerade/actions/runs/46999394040), listagem RustFS | Atendido | Produtos, preços e séries BCB observados em 02/12 |
| RF-02 | OBJ-01 | ADR 001 | `src/tcg/storage.py` | `test_minio_recusa_sobrescrita_e_condicao_de_corrida`, segunda coleta e listagem | Atendido | Checagem HEAD e condição de escrita |
| RF-03 | OBJ-01 | ADR 002 | `src/tcg/silver.py` | `tests/test_silver.py`, `DESCRIBE` antes da publicação | Atendido | Cinco Parquets e quarentena verificável |
| RF-04 | OBJ-03 | ADR 003 | `src/tcg/gold.py`, `gold.sql` | `tests/test_gold.py`, rebuild de nove coleções e listagem RustFS | Atendido | Fatos e dimensões mantêm o grão |
| RF-05 | OBJ-01, OBJ-06 | ADR 003 | `src/tcg/gold.sql` | `test_asof_fim_de_semana_feriado_e_dia_util` | Atendido | O feriado não recebe cotação futura |
| RF-06 | OBJ-01, OBJ-02, OBJ-04 | ADR 003 | `src/tcg/analytics.py`, `dashboard/app.py` | `test_rank_decomposto_indices_risco_e_concentracao`, painel em Firefox | Atendido | Métricas verificadas com fixture. Ranking real espera nova coleta |
| RF-07 | OBJ-03, OBJ-05 | ADR 003 | `src/tcg/analytics.py`, `dashboard/app.py` | `test_rank_decomposto_indices_risco_e_concentracao`, painel em Firefox | Atendido | Dados compartilhados e cobertura visíveis |
| RF-08 | OBJ-06 | ADR 004 | `src/tcg/portfolio.py`, `dashboard/app.py` | `tests/test_portfolio.py`, Parquet comum de 02/12 | Atendido | Cinco estratégias, dois cenários e bloqueio de publicação de CDI pendente |
| RNF-01 | OBJ-01…06 | ADR 002 | `src/tcg/pipeline.py` | `test_reprocessamento_preserva_grao`, rebuild manual no Actions | Atendido | Rebuild local, publicação de novas chaves |
| RNF-02 | OBJ-01…06 | ADR 001 e 002 | `.github/workflows/`, `README.md` | [Actions](https://github.com/mattusi/mackenzie-twilight-masquerade/actions), evidências de clone e Git | Atendido | Agenda configurada e execução manual confirmada. Primeira execução por horário prevista para 03/12 |
| RF-09 | OBJ-01 | Plano · extensão do arquivo TCGCSV | `src/tcg/archive.py`, `dashboard/app.py` | `tests/test_archive.py`, [evidência do arquivo](evidencias/arquivo-tcgcsv-2026-12-02.md) | Atendido | A série arquivada tem origem e data próprias, com reprocessamento a partir do cache |
