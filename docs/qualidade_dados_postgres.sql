SELECT
    COUNT(*) AS total_registros,

    COUNT(*) FILTER (
        WHERE id IS NULL
           OR title IS NULL
           OR category IS NULL
           OR price IS NULL
           OR processing_date IS NULL
    ) AS registros_com_nulos,

    COUNT(*) FILTER (
        WHERE price < 0
           OR price_with_discount < 0
    ) AS precos_invalidos,

    COUNT(*) FILTER (
        WHERE discount_percentage < 0
           OR discount_percentage > 100
    ) AS descontos_invalidos,

    COUNT(*) FILTER (
        WHERE rating < 0
           OR rating > 5
    ) AS avaliacoes_invalidas

FROM produtos;