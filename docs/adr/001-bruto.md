# ADR 001 · Bruto imutável

Chave por fonte, coleção e dia. HEAD evita baixar novamente um objeto já
coletado; a gravação condicional protege o intervalo entre HEAD e PUT.
O job completa os arquivos faltantes depois de uma falha parcial. Preços
só são atribuídos à data UTC da atualização publicada pelo TCGCSV.
