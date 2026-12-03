# Escopo

Projeto individual de Data Collection and Storage. A coleção desta entrega é
TWM (23473). Leia as silvers da turma. Escreva somente nas partições desta
coleção. Exclusão ou substituição de objetos do bucket exige autorização do
aluno. O formulário só pode ser preenchido mediante autorização do aluno.

Use Python 3.12, uv, pytest, DuckDB e Streamlit. Guarde segredos no `.env`
ignorado e nos secrets do job. Evite valores de segredos em logs e artefatos.
Siga a ordem persona → objetivos → spec → plano → tarefas → implementação →
ATAM. Confira o contrato Parquet e execute os testes antes da primeira escrita
da silver. Commits de implementação seguem `tipo(T-xx): descrição [RF-yy]`.

## Comandos permitidos e restrições

- Permitidos: `uv sync --locked`, `uv run --locked pytest ...`,
  `PYTHONPATH=src uv run --locked python -m tcg coletar|reconstruir|executar|importar-arquivo|backup`,
  `PYTHONPATH=src uv run --locked streamlit run dashboard/app.py`, consultas
  somente leitura no DuckDB e inspeções com `git status`/`git log`/`git diff`.
- Proibidos sem autorização explícita do aluno: sobrescrever ou apagar objetos
  existentes no bucket da turma (`--publicar` em chaves já existentes),
  versionar `.env` ou credenciais e preencher o formulário de entrega.
