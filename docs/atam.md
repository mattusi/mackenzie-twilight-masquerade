# ATAM

A arquitetura foi conferida com o primeiro bruto real, os dados compartilhados
e a simulação automatizada de feriado, CDI atrasado e preço ausente.

## Árvore de utilidade

- Utilidade para o colecionador
  - Continuidade da série · importância alta, risco alto · C1
  - Integridade compartilhada · importância alta, risco médio · C2
  - Correção da conversão · importância alta, risco médio · C3
  - Comparabilidade da carteira · importância alta, risco médio · C4

## Cenários de seis partes

| ID | Fonte | Estímulo | Artefato | Ambiente | Resposta | Medida |
| --- | --- | --- | --- | --- | --- | --- |
| C1 | Agendador | TCGCSV responde 503 ou ainda serve a data anterior | Coletor | Operação diária após 20h UTC | Repete com espera crescente, preserva as chaves válidas e registra falha | Uma chave por fonte e data, ou data explicitamente ausente |
| C2 | Colega ou reprocessamento | Esquema divergente ou nova tentativa no mesmo dia | Silver e leitura da turma | Bucket compartilhado | Valida tipos antes de publicar, separa partições e recusa nova gravação da mesma chave | Cinco esquemas DuckDB coerentes e nenhuma duplicata no grão |
| C3 | Calendário bancário | Sábado, domingo ou feriado sem PTAX | Fato de câmbio | Preço TCGCSV disponível | Seleciona o fechamento anterior e guarda sua data | 10–12/10 usam 09/10 e 13/10 usa 13/10 no teste |
| C4 | Colecionador ou BCB | Muda a hipótese de taxa, falta preço ou CDI chega depois | Simulador | Carteira já composta | Recalcula a liquidação, marca preços carregados e aguarda CDI para publicar | Composição fixa, taxa comparável, sem anúncio de valor provisório no placar |

## Riscos, sensibilidade e trade-offs

### Riscos

- Um snapshot perdido na fonte não é reconstituído pelo endpoint atual.
  A agenda tem folga após a atualização e falhas deixam lacunas visíveis
  (ADR 001).
- O CDI de sexta-feira é divulgado pelo BCB apenas no dia útil seguinte;
  no fechamento de sábado `12/12`, as datas `11/12` e `12/12` podem ficar
  provisórias até a publicação oficial (ADR 004).

### Pontos de sensibilidade

- A taxa de venda afeta a liquidação em proporção ao valor bruto dos
  ativos. CDI e dólar ficam iguais com ou sem taxa de venda. Com PTAX
  de compra menor que a de venda, aparece perda já no dia inicial do
  dólar. O painel mostra ambos os cenários (ADR 004).
- O limiar de orçamento com unidades inteiras (R$ 1.000 no total e R$ 100
  por carta na cesta) é sensível ao nível de preço de coleções lançadas em
  2024: em TWM, o Booster Box e as dez cartas mais caras superam o teto por
  item, deixando `selado` e `cesta_raras` 100% em caixa/CDI (ADR 004).
- O DuckDB usa um exemplar por produto para evitar somar acabamentos.
  A ordem de preferência é uma escolha sensível em coleções com preços
  muito diferentes por acabamento (ADR 003).

### Trade-offs

- As comparações entre coleções em janela comum priorizam comparabilidade
  em vez de extensão da série, podendo exibir menos dias que os históricos
  individuais (ADR 003).
- Atrasar a publicação da carteira até o CDI estar disponível preserva a
  consistência do placar comum em troca de latência de um dia útil,
  enquanto o painel local explica o valor provisório (ADR 002 e ADR 004).
- Manter `raw/` e os snapshots diários imutáveis (`put_new`) enquanto
  tabelas derivadas cumulativas são atualizadas nas chaves canônicas
  (`put_derived`) preserva auditabilidade sem fragmentar o contrato comum
  em múltiplos arquivos com hash (ADR 002).
