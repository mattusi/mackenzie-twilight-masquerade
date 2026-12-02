# ADR 003 · Estrela e métodos das cinco perguntas

A chave do fato de preços é (group_id, product_id, acabamento, data).
Dimensões são produto, coleção, data e acabamento; fato de câmbio tem uma
linha por dia, com a data do boletim. A venda serve às perguntas Q1–Q5;
a compra serve à liquidação da carteira. Q1 preserva acabamento. Q2–Q5
escolhem um exemplar por produto, com prioridade Normal, Holofoil,
Reverse Holofoil e ordem alfabética para os demais acabamentos. A escolha
é feita entre preços do dia. Q2 usa a média de selados e a soma das cartas
Double Rare ou superiores. Q3 usa a base comum das coleções com cobertura
comparável, Q4 usa o último dia de cada coleção e Q5 calcula volatilidade
somente entre dias consecutivos com observações. Dias desde o lançamento
são calculados na consulta. Cada preço aponta a chave raw.
