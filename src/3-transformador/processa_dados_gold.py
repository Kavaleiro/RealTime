from datetime import datetime, timezone

def processar_dados_gold(produtos):
    produtos_tratados = []
    
    for produto in produtos:
        #Preco do produto
        preco = float(produto['price'])
        #percentual do desconto
        desconto_percent = float(produto['discountPercentage'])
        #valor do desconto
        valor_desconto = preco * (desconto_percent / 100)
        #Preço final
        preco_final = preco - valor_desconto

        #Criando um novo registro
        produto_tratado = {
            "id": int(produto["id"]),
            "title": produto["title"].strip(),
            "category": produto["category"].lower().strip(),
            "price": round(preco, 2),
            "discount_percentage": desconto_percent,
            "discount_amount": round(valor_desconto, 2),
            "price_with_discount": round(preco_final, 2),
            "rating": float(produto["rating"]),
            "processing_date": datetime.now(timezone.utc).isoformat()
        }

        produtos_tratados.append(produto_tratado)
    
    return produtos_tratados