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

- Um snapshot perdido na fonte não é reconstituído pelo endpoint atual.
  A agenda tem folga após a atualização e falhas deixam lacunas visíveis
  (ADR 001).
- O DuckDB usa um exemplar por produto para evitar somar acabamentos.
  A ordem de preferência é uma escolha sensível em coleções com preços
  muito diferentes por acabamento. As comparações entre coleções podem
  ter menos dias que os históricos individuais (ADR 003).
- O CDI de um dia útil aparece posteriormente. Atrasar a publicação da
  carteira mantém o placar comum consistente, enquanto o painel local
  explica o valor provisório (ADR 002 e ADR 004).
- A taxa de venda afeta a liquidação em proporção ao valor bruto dos
  ativos. CDI e dólar ficam iguais com ou sem taxa de venda. Com PTAX
  de compra menor que a de venda, aparece perda já no dia inicial do
  dólar. O painel mostra ambos os cenários (ADR 004).
- Imutabilidade protege os colegas e simplifica reexecuções. Reparar um
  Parquet já publicado na chave comum exige coordenação. A cópia local
  pode ser reconstruída e os resultados inéditos podem ser publicados
  separadamente (ADR 002).
