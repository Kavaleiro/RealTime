import requests
import json
import pandas as pd

# 1. Endpoint e headers
URL = "https://dummyjson.com/products"
headers = {"accept": "application/json"}

# 2. Requisição GET
response = requests.get(URL, headers=headers, params={"limit": 5}, timeout=30)

# 3. Verificar status
print(f"Status Code: {response.status_code}")

if response.status_code != 200:
    print(f"Erro: {response.text}")
    exit(1)

# 4. Validar JSON
data = response.json()
print(f"Total de produtos na API: {data.get('total', 'N/A')}")
print(f"Produtos retornados: {len(data.get('products', []))}")

dados = pd.DataFrame(data.get('products', []))

print(dados)
# 5. Exibir amostra
#print("\nAmostra do primeiro produto:")
#print(json.dumps(data['products'][0], indent=2, ensure_ascii=False))