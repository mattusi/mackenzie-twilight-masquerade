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
