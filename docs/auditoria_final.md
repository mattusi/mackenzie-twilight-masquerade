# Auditoria de 02/12/2026

| Item | Estado | Evidência |
| --- | --- | --- |
| Spec antes do código | Cumprido | `specs/spec.md:5` a `specs/spec.md:14`. Os commits de documentação precedem `4dc67da`. |
| Coleta e imutabilidade | Cumprido | `src/tcg/collect.py:76`, `src/tcg/storage.py:72` e [execução manual](https://github.com/mattusi/mackenzie-twilight-masquerade/actions/runs/46999394040). Duas execuções encontraram as mesmas chaves no bruto. |
| Contrato e modelo | Cumprido | `src/tcg/silver.py:217`, `src/tcg/gold.sql:33` e `docs/evidencias/rustfs-2026-12-02.txt`. A silver foi conferida com DuckDB antes da escrita. |
| Questões e carteira | Cumprido | `dashboard/app.py:59`, `dashboard/app.py:127`, `dashboard/app.py:192` e `src/tcg/portfolio.py:79`. Painéis verificados no Firefox. Com uma observação própria, o ranking aguarda a segunda coleta. |
| Testes | Cumprido | [CI com VCR e MinIO](https://github.com/mattusi/mackenzie-twilight-masquerade/actions/runs/47000252105) executou 10 testes com sucesso. No Mac, 9 passaram e o teste Docker foi executado no CI. |
| Operação | Cumprido | `README.md:11`, `.github/workflows/coleta.yml:4` e [rebuild em Actions](https://github.com/mattusi/mackenzie-twilight-masquerade/actions/runs/47000251222). O clone limpo reconstruiu 50.301 preços de nove coleções e exibiu o painel em BRL e USD. Primeira execução agendada prevista para 03/12. |
| Segredos e backup | Cumprido | `.env` ignorado, dois secrets no Actions e valores conferidos contra todo o histórico Git. Cinco arquivos originais guardados fora do repositório e listados por SHA-256 em `docs/evidencias/rustfs-2026-12-02.txt`. |
| Artefatos SDD e ATAM | Cumprido | `specs/tasks.md`, `docs/adr/`, `docs/atam.md` e `docs/rastreabilidade.md`. A estratégia própria aparece no ADR 004 antes da primeira simulação. |
| Histórico de prompts | Parcial | `docs/prompts.md` registra o pedido recebido e as etapas CREATE executadas na mesma conversa. A interação não teve uma mensagem separada por etapa. |

A coleta começou em 02/12/2026. Atividade anterior à primeira observação
não compõe a série da coleção. O atendimento de mentoria de 05/12 ainda
está pendente e tem roteiro em `docs/pendencias_aula08.md`.

## Extensão histórica · 02/12/2026

A aba opcional **Arquivo TCGCSV** mostra 39 snapshots de Twilight
Masquerade anteriores à primeira coleta do job. O Parquet compactado
inclui somente o grupo da coleção. A origem e o SHA-256 dos arquivos
são visíveis no painel. O teste de repetição do intervalo a partir
do cache gerou os mesmos bytes sem acesso à rede.
[Ver evidência](evidencias/arquivo-tcgcsv-2026-12-02.md).
