# Mentoria de 05/12/2026

- Mostrar o índice da coleção, trocar BRL por USD e abrir uma carta no
  TCGplayer. Em **Histórico da turma**, mostrar a janela das coleções e
  a cobertura por data.
- Na carteira, alternar taxa de 15% e 0%, abrir a composição e explicar
  unidades inteiras, caixa, preço carregado e CDI pendente.
- Na consulta `src/tcg/analytics.py`, escolher um resultado, buscar
  as linhas de `fato_preco_diario` e abrir a `chave_raw` no RustFS.
- Em horário posterior à atualização, repetir `tcg coletar` e explicar
  as mensagens de chaves existentes e a condição `If-None-Match`.
- Confirmar que a agenda diária continuou executando e atualizar no README
  a lista de lacunas caso alguma coleta tenha falhado.
