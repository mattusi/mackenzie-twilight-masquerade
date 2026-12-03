# ADR 004 · Carteiras e taxa

Composição definida antes do primeiro cálculo. A carteira própria reserva
R$ 500 para o selado mais barato com preço positivo na estreia e R$ 100
para cada uma das cinco cartas de raridade Double Rare ou superior de
menor preço acima de US$ 1 na mesma data. Se houver empate, prevalece o
product_id menor. Usa unidades inteiras e o caixa remanescente rende CDI.

A carteira de selado escolhe o booster box com preço; quando indisponível,
usa o selado de maior preço. A cesta distribui R$ 100 a cada uma das dez
cartas mais caras na estreia; Code Cards ficam fora das estratégias.
O D0 usa PTAX de venda; a liquidação usa PTAX de compra, com hipótese de
taxa de 15% e cenário a 0%. CDI começa depois do aporte; o caixa e a
referência capitalizam pela taxa publicada. Preços faltantes carregam
apenas a última observação do mesmo acabamento e sinalizam a data.

## Efeitos observados no D0 de TWM (02/12/2026) e compatibilidade com a turma

- **Unidades inteiras em TWM:** na estreia (`2026-12-02`, PTAX venda 5,5912),
  o Twilight Masquerade Booster Box custa US$ 324,70 (R$ 1.815,46 > R$ 1.000)
  e todas as dez cartas mais caras custam entre US$ 23,32 e US$ 233,32
  (R$ 130,39 a R$ 1.304,54 > R$ 100 por carta). Sob a regra literal de unidades
  inteiras, `selado` e `cesta_raras` compram 0 unidades e permanecem 100% em
  caixa rendendo CDI; apenas `propria` aloca em ativos TCG (9 Booster Packs e
  73 cartas em cinco Double Rare+ acima de US$ 1).
- **Placar da turma com benchmarks a taxa zero:** colegas que gravam `cdi` e
  `dolar` somente com `taxa_venda = 0.0` (enquanto gravam as carteiras TCG com
  `taxa_venda = 0.15`) continuam incluídos na comparação a 15%, pois a taxa de
  venda não altera o rendimento de CDI nem de dólar.
- **Datas do placar:** a comparação usa pelo menos duas datas finalizadas
  em comum para cada par (selado/CDI e cesta/dólar). Se a data em comum
  inicial for posterior à primeira observação da coleção, o retorno de
  cada série parte do valor de liquidação na primeira data em comum.
  Quando a comparação inclui o D0, o retorno continua sobre os R$ 1.000
  aportados. A tabela de estratégias mantém as datas de cada série.
- **Atraso do CDI na janela final:** o BCB publica o CDI de sexta-feira apenas
  no dia útil seguinte (segunda-feira). Por isso, no fechamento de sábado
  `12/12`, as datas `11/12` e `12/12` podem permanecer provisórias caso o BCB
  ainda não tenha divulgado a taxa de `11/12`.
