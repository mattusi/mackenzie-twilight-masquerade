# Especificação

| ID · objetivo · aula | Dado | Quando | Então |
| --- | --- | --- | --- |
| RF-01 · OBJ-01 · 02/03 | Dia atual após a atualização do TCGCSV | O job roda | Coleta produtos, preços, PTAX e CDI com User-Agent, espaçamento e repetição; cada resposta fica disponível no bruto |
| RF-02 · OBJ-01 · 01/02/03 | Uma chave do bruto já existe | Outra coleta tenta gravá-la | O conteúdo anterior se mantém e a série não ganha linhas |
| RF-03 · OBJ-01 · 04/07 | Lotes brutos e contrato comum | O lote passa pela silver | Produz os cinco Parquets tipados; nulos ficam nulos e inválidos vão à quarentena com motivo |
| RF-04 · OBJ-03 · 04/05 | Silvers próprias e da turma | DuckDB monta a gold | Disponibiliza os dois fatos e quatro dimensões com chaves do grão documentado |
| RF-05 · OBJ-01/06 · 03/04 | Dia útil, fim de semana ou feriado | A gold converte USD em BRL | Usa a PTAX de venda do fechamento atual ou anterior, com data de origem; CDI só rende quando publicado |
| RF-06 · OBJ-01/02/04 · projeto | Preços próprios nas datas observadas | O usuário abre os painéis da coleção | Vê rankings e seus efeitos, os índices de raras e selados e a concentração por raridade, com conversão BRL/USD e origem |
| RF-07 · OBJ-03/05 · projeto | Silvers de colegas no contrato | O usuário abre a comparação | Vê índices base 100 com PTAX e retorno versus volatilidade, com identificação, imagem e link dos produtos citados |
| RF-08 · OBJ-06 · projeto | R$ 1.000 na primeira observação | O pipeline simula as cinco estratégias | Quantidades e escolhas permanecem fixas, há liquidação diária com e sem taxa, preço carregado sinalizado e placar da turma. O placar exclui datas provisórias, compara cada par nas datas em comum e dá prioridade à publicação canônica em caso de duplicata |
| RNF-01 · OBJ-01…06 · 04 | Mesmo conjunto de objetos brutos | O comando de rebuild roda duas vezes | Reconstrói silver e gold localmente com grãos e valores estáveis e atualiza as chaves canônicas derivadas sem sobrescrever o bruto |
| RNF-02 · OBJ-01…06 · 01/04/07 | Clone limpo com ambiente configurado | A pessoa segue o README | Testes de unidade e integração rodam; agenda usa secrets e as lacunas ficam declaradas |
| RF-09 · OBJ-01 · extensão de 02/12 | Arquivos históricos do TCGCSV anteriores à primeira coleta do projeto | O usuário importa um intervalo e abre o painel de arquivo | Vê os preços em USD por produto e acabamento, com data, origem e SHA-256 do arquivo, identificados como histórico importado |
| RF-10 · OBJ-01 · 03/07 | A fonte ainda serve o snapshot de ontem ou a coleta de hoje está incompleta | O job tenta coletar antes da janela ou recebe dados inválidos | Nenhum bruto é publicado até que o lote pendente seja validado. Repetir um dia anterior apenas confirma as chaves existentes |
| RF-11 · OBJ-01…06 · 07 | Silver validada e estrela calculada | O pipeline se prepara para publicar | Reconcilia os preços do bruto com silver e quarentena, verifica unicidade e recalcula contagens e valores da gold antes de escrever |
| RF-12 · OBJ-06 · 03/07 | Há valores da carteira aguardando CDI | O fechamento consulta novamente o Banco Central | Publica somente datas cujo cálculo já se completa e registra datas que permanecem provisórias |
| RNF-03 · OBJ-01…06 · 07 | Código no CI ou preparação de entrega | O repositório é verificado e o bruto é copiado | CI exige 80% de cobertura sem Docker e roda MinIO em job separado. O backup local e sua listagem se atualizam sem alterar o bucket |
