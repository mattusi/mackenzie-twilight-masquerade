# Registro de prompts e decisões

## Pedido recebido em 02/12/2026

> Let's do the Final project that is open on Firefox, you can ask me questions, use my computer, create Repos, basically everything you need to do to make the project a reality.
> Only two things require explict permission from me first, destructive actions on the class bucket and filling out the delivery form for the project
> Don't over-engineer this btw

## Retrospectiva CREATE · 02/12/2026

O projeto foi conduzido numa única conversa. Os blocos abaixo foram
redigidos em retrospecto para registrar os pedidos de trabalho e as
decisões verificáveis de cada etapa. A conversa original confirma o
pedido geral acima. As etapas iniciais foram executadas dentro desse
pedido, sem prompts CREATE separados enviados pelo aluno.

| Etapa | C · Personagem | R · Pedido | E · Exemplo | A · Ajuste | T · Tipo de saída | E · Evidência |
| --- | --- | --- | --- | --- | --- | --- |
| Escopo | Engenheiro de dados | Leia o enunciado e escolha uma coleção elegível | Consulte `raw/tcgplayer/group_id=...` para identificar as ocupadas | Escreva somente na partição escolhida | Regras do agente e coleção no README | TWM estava livre e foi registrada como grupo 23473 |
| Persona | Colecionador brasileiro | Descreva a decisão que o painel precisa apoiar | Comparar guardar uma carta ilustrada com guardar um booster | Considere preço dos EUA e orçamento em BRL | Persona e necessidades | [Persona](00_persona.md) |
| Objetivos | Analista de dados | Transforme as decisões do colecionador em perguntas verificáveis | Explique quanto do retorno veio da carta e quanto veio do dólar | Mantenha os limites de preço em USD e a visualização em BRL | Objetivos com critérios de sucesso | [Objetivos de negócio](01_objetivos_negocio.md) |
| Especificação | Engenheiro de qualidade | Defina critérios verificáveis para coleta, modelagem, painel e carteira | Dia sem boletim usa o fechamento anterior | Preserve valores nulos e a chave do bruto | Requisitos Dado/Quando/Então | [Especificação](../specs/spec.md) |
| Plano | Arquiteto de dados | Defina o menor fluxo que atenda ao contrato da turma | TCGCSV e Banco Central → RustFS → DuckDB → Streamlit | Separe o agendador diário das análises | C4 e decisões de arquitetura | [Plano](../specs/plan.md) e [ADRs](adr/) |
| Implementação | Desenvolvedor de dados | Implemente coleta, validação, gold e carteira | Uma segunda execução mantém as mesmas chaves brutas | Preserve unidades inteiras, datas observadas e rastreabilidade | Código, testes e job | Coleta real iniciada em 02/12 e execução confirmada no Actions |
| Validação | Auditor do projeto | Compare os requisitos com resultados reproduzíveis | Reconstrua a gold a partir de um clone limpo | Registre limitações, falhas e evidências | ATAM, matriz e auditoria | [ATAM](atam.md), [rastreabilidade](rastreabilidade.md) e [auditoria](auditoria_final.md) |

## Retrospectiva da extensão histórica · 02/12/2026

**C — Personagem.** Engenheiro de dados responsável pela procedência dos
preços de Twilight Masquerade.

**R — Pedido.** Recupere os snapshots diários do TCGCSV de 24/10 a 01/12,
extraindo somente a categoria Pokémon e o grupo 23473.

**E — Exemplo.** Em 24/10/2026, o snapshot registra Greninja ex
(214/167), Holofoil, com preço de mercado de US$ 262,81.

**A — Ajuste.** Baixe cada arquivo uma vez, preserve nulos e publique
no painel a data original e a procedência. A coleta diária do projeto
tem início em 02/12/2026.

**T — Tipo de saída.** Comando local reproduzível, Parquet com URL do
arquivo, caminho interno e SHA-256, e aba de histórico em USD.

**E — Evidência.** Os requisitos e o teste desse fluxo estão em
[RF-09 e T-07](../specs/tasks.md), com o comando no [README](../README.md).

## Pedido de conclusão dos itens da auditoria · 02/12/2026

> Nice! Can you fix all of those gaps? I'll check tomorrow run and then talk to you afterwards

O pedido levou à validação do lote antes de gravar o bruto e antes de
publicar a gold, à reconciliação de CDI no fechamento, ao replay
somente leitura, ao backup verificável e à avaliação das seis estações
da Aula 07. O registro da execução atual está no
[CI](https://github.com/mattusi/mackenzie-twilight-masquerade/actions/runs/47005532013),
na [exportação da bancada](../aula_07_testes/evidencia_bancada.md) e
na [auditoria de 14 pontos](auditoria_final.md).

## Auditoria independente e correções · 02/12/2026

> Can you please check GPT sol work to make sure it matches all the reqs for the project? If you need the url for the instructions here it is: https://afonsolelis.github.io/aulas_mackenzie/aulas/data_collection_and_storage/aula_08_mentoria_e_entrega_do_projeto_final/material/material_aula_08_mentoria_e_entrega_do_projeto_final.html#s4
>
> Yes please fix them
>
> I give my go-ahead

A auditoria independente contra o enunciado da Aula 08 e a página de
direcionamentos identificou e corrigiu:

- `parse_ptax` descartava `"Fechamento PTAX"` de `CotacaoMoedaDia`, deixando
  `2026-12-02` ausente da silver própria; `gold.sql` passou a priorizar a
  silver local no `fato_cambio_diario`.
- `class_score` passou a incluir benchmarks `cdi`/`dolar` publicados com
  `taxa_venda = 0.0` por colegas, recuperando `DRI` e `MEG` no placar da turma
  (6/6 coleções multidiárias).
- `publish_silver` e `publish_portfolio` passaram a atualizar as chaves
  canônicas únicas (`colecao.parquet`, `produto.parquet`, `cambio.parquet`,
  `cdi.parquet`, `carteira.parquet`) via `put_derived` (com `raw/` e snapshots
  diários mantidos imutáveis via `put_new`).
- `dashboard/app.py`, `docs/adr/002-derivadas.md`, `docs/adr/004-carteira.md`,
  `docs/atam.md`, `docs/pendencias_aula08.md`, `docs/rastreabilidade.md`,
  `docs/auditoria_final.md`, `AGENTS.md`, `README.md`, `specs/spec.md`,
  `specs/plan.md` e `.github/workflows/coleta.yml` foram alinhados aos requisitos
  da Aula 08. Após autorização explícita do aluno, `reconstruir --publicar`
  atualizou as derivadas canônicas no RustFS (verificadas via DuckDB `DESCRIBE`)
  e os commits foram registrados na ordem SDD e enviados ao GitHub.

## Conferência das correções e pedido de ajuste · 02/12/2026

> Check the refiments that gemini did and see if there is anything we're missing from the project
>
> Fix whats missing

A conferência reproduziu dois problemas no placar: uma data com CDI
pendente entrava na classificação e uma data extra no CDI ou no dólar
podia excluir a estratégia comparada. Depois do pedido de ajuste, a
[especificação](../specs/spec.md) e o [ADR 004](adr/004-carteira.md)
registraram a regra de datas em comum antes da correção com testes.
A [auditoria final](auditoria_final.md) registra a verificação do RustFS
e do backup.

## Verificação do agendamento no GitHub Actions · 03/12/2026

> Can you please check the github actions scheduled runs and see if the daily collection is running?
>
> Ok so just confirming there isn't anything wrong with the yml or the script themselfs? this was a github error?
>
> Got it, please update the PROMPTS.md file and commit and push the changes

A conferência no GitHub Actions (`mattusi/mackenzie-twilight-masquerade`)
confirmou que o workflow [coleta.yml](../.github/workflows/coleta.yml)
permanece `active` em `main`, sem nenhum disparo automático (`schedule`)
registrado para a janela de 03/12 às 20h27 UTC (17h27 BRT) — todas as
três execuções anteriores foram manuais (`workflow_dispatch`). A revisão
do YAML (parse, expressões cron POSIX `'27 20 2-12 12 *'` e
`'15 1 13 12 *'`, guardas `if:` e timeout) e dos scripts de coleta e
rebuild (`src/tcg/__main__.py`, `src/tcg/collect.py`,
`src/tcg/pipeline.py`, `src/tcg/silver.py` e `src/tcg/storage.py`) não
encontrou erro de configuração ou código; a ausência do disparo foi
atribuída ao agendador best-effort do GitHub Actions (repositório criado
há menos de 24 h e instabilidades recentes no serviço). As atualizações
documentais da [recuperação manual de 03/12](auditoria_final.md#verificação-de-0312)
foram registradas e enviadas ao repositório.
