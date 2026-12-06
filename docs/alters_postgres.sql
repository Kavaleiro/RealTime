CREATE TABLE IF NOT EXISTS etl_arquivos (
    arquivo_s3 TEXT PRIMARY KEY,
    data_processamento TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    quantidade_registros INTEGER NOT NULL
);
##Alterando produtos 
ALTER TABLE produtos
ADD COLUMN IF NOT EXISTS snapshot_id TEXT;

SELECT
    id,
    title,
    snapshot_id
FROM produtos
LIMIT 10;

####
SELECT *
FROM produtos
ORDER BY processing_date DESC;
####
#Conta os registros
SELECT COUNT(*) AS total_produtos
FROM produtos;
####
#Consultar arquivos processados
SELECT *
FROM etl_arquivos
ORDER BY data_processamento DESC;
####
SELECT
    column_name,
    data_type
FROM information_schema.columns
WHERE table_name = 'produtos'
ORDER BY ordinal_position;