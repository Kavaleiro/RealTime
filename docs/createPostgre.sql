CREATE TABLE produtos (
    id INTEGER NOT NULL,
    title VARCHAR(255) NOT NULL,
    category VARCHAR(100),
    price NUMERIC(10,2),
    discount_percentage NUMERIC(5,2),
    discount_amount NUMERIC(10,2),
    price_with_discount NUMERIC(10,2),
    rating NUMERIC(3,2),
    processing_date TIMESTAMPTZ NOT NULL
);

##Verificando os types de cada coluna 
SELECT
    column_name,
    data_type
FROM information_schema.columns
WHERE table_name = 'produtos'
ORDER BY ordinal_position;