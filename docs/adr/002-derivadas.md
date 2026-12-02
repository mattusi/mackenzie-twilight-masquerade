# ADR 002 · Rebuild e publicação

O rebuild gera uma nova cópia local da silver e da gold com base no bruto.
No bucket, a primeira publicação usa as chaves do contrato. Preços diários
têm chave por dia. Produtos e datas de câmbio ou CDI inéditos entram em
Parquet incremental da própria coleção. Metadados de produtos já publicados
são estáveis para manter o grão compartilhado. Uma correção destrutiva
exige autorização. A gold publicada tem snapshots datados para auditoria.
