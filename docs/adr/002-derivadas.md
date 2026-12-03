# ADR 002 · Rebuild e publicação

O rebuild gera uma nova cópia local da silver e da gold com base no bruto.
No bucket, a escrita separa objetos imutáveis de tabelas derivadas cumulativas:

- `put_new` (checagem HEAD + `IfNoneMatch="*"`): protege `raw/`, os arquivos
  diários `silver/preco_diario/group_id=23473/data=.../preco.parquet`, a
  `quarentena/` e os snapshots datados `gold/group_id=23473/data=.../*.parquet`.
- `put_derived` (restrito a `silver/`, `gold/` e `gold_turma/` dentro de
  `group_id=23473`, bloqueando qualquer escrita em `raw/` ou outra coleção):
  atualiza os arquivos canônicos únicos exigidos pelo contrato comum
  (`colecao.parquet`, `produto.parquet`, `cambio.parquet`, `cdi.parquet` e
  `gold_turma/carteira/group_id=23473/carteira.parquet`) para que a leitura da
  turma funcione tanto com curinga quanto pelo caminho exato do enunciado.

Na leitura das carteiras da turma, a chave canônica prevalece sobre
arquivos legados para a mesma data, coleção, estratégia e taxa. Uma linha
que existe apenas em um arquivo legado segue disponível.

Qualquer substituição de objeto já existente no bucket compartilhado exige
autorização prévia do aluno (ver `AGENTS.md`).
