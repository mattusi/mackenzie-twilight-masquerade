# Mentoria de 05/12/2026

Abra o `main` atualizado, configure o ambiente conforme o README e
tenha o dashboard e o terminal abertos. A mentoria é pela manhã. O
TCGCSV atualiza depois das 20h UTC, então use o último snapshot
completo disponível para demonstrar a coleta.

## Roteiro da demonstração

1. **Seguir um número até a origem.** Greninja ex Holofoil, produto
   550258, tinha preço de mercado de US$ 233,32 em 02/12. Com a PTAX
   venda de 5,5912 do mesmo dia, o fato mostra R$ 1.304,54. A consulta
   abaixo mostra os valores e a chave do JSON bruto.

   ```sql
   SELECT data, product_id, acabamento, market_price, market_price_brl,
          cotacao_venda, data_ptax, chave_raw
   FROM fato_preco_diario
   WHERE group_id = 23473 AND product_id = 550258
   ORDER BY data, acabamento;
   ```

2. **Seguir uma decisão até o teste.** Parta do RF-05 da especificação,
   abra o ADR 003 e a consulta `ASOF LEFT JOIN` de `src/tcg/gold.sql`.
   Mostre `test_asof_fim_de_semana_feriado_e_dia_util` em
   `tests/test_gold.py`. Ele comprova que o feriado usa uma PTAX anterior.
3. **Repetir sem duplicar.** Troque a data do exemplo pelo último dia
   completo visível no RustFS. Com `--dia`, o coletor verifica as chaves
   existentes. Reexecute o rebuild e mostre os testes sem Docker na
   máquina local e a integração MinIO no CI.

   ```sh
   export PYTHONPATH=src
   uv run --locked python -m tcg coletar --dia 2026-12-03
   uv run --locked python -m tcg reconstruir
   uv run --locked pytest -q -m 'not docker' --cov=src --cov-fail-under=80
   ```

## Conferência até a entrega

| Data | Conferência |
| --- | --- |
| 03/12 às 17h27 BRT | Snapshot recuperado manualmente; nova partição e Q1 com duas datas conferidos na [auditoria](auditoria_final.md#verificação-de-0312). Confirmar próximo disparo no Actions |
| 05/12 pela manhã | Demonstrar os três passos e anotar dúvidas ou pendências da avaliação |
| 12/12 até 23h59 BRT | Atualizar o backup e a listagem, declarar eventuais lacunas no README, conferir a reconciliação do CDI e fechar a auditoria |

## Dúvidas para a mentoria

1. **[RF-08 · ADR 004 · `src/tcg/portfolio.py`]** Em TWM (`2026-12-02`), o
   Booster Box custa R$ 1.815,46 (> R$ 1.000) e todas as dez cartas mais caras
   custam mais de R$ 130 (> R$ 100 por carta), então `selado` e `cesta_raras`
   alocam 0 unidades inteiras e ficam 100% em caixa rendendo CDI. Devemos
   manter estritamente a regra literal do enunciado?
2. **[RF-12 · ADR 004 · `.github/workflows/coleta.yml`]** Como a entrega fecha
   no sábado `12/12` às 23h59 e o BCB divulga o CDI de sexta-feira (`11/12`)
   somente na segunda-feira (`14/12`), é preferível reter `11/12` e `12/12`
   como provisórios fora de `gold_turma/carteira/` ou publicá-los com CDI 0%
   nessa data limite?

## Verificações concluídas em 02/12

- A leitura do prefixo de carteira de TWM agora retorna 10 linhas com
  10 chaves únicas. O arquivo datado conserva o esquema com zero linhas,
  pois o RustFS recusou a exclusão. A carteira canônica guarda todas as
  10 linhas da estreia. Veja a [auditoria](auditoria_final.md).
- A origem da PTAX no fato de câmbio publicado aponta para o JSON
  bruto de TWM. O backup local conferiu os cinco objetos brutos disponíveis.
