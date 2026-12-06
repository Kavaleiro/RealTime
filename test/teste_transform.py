import json
import requests
from processa_dados_gold import processar_dados_gold

# 1. Configurações da API
endpoint = "products"
URL = f"https://dummyjson.com/{endpoint}"
headers = {"accept": "application/json"}

# 2. Requisição GET
response = requests.get(URL, headers=headers, params={"limit": 30}, timeout=30)
response.raise_for_status()

# 3. Converte para JSON e extrai a lista de produtos
dados_json = response.json()
lista_produtos = dados_json.get('products', [])

# 4. Executa a transformação usando a função do seu arquivo processa_dados_gold.py
resultado = processar_dados_gold(lista_produtos)

# 5. Exibe o primeiro produto tratado de forma formatada
print(json.dumps(
    resultado[0],
    indent=4,
    ensure_ascii=False
))

# 6. Informa a quantidade processada
print(f"\nProdutos processados: {len(resultado)}")