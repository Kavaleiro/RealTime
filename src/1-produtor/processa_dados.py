import pandas as pd

def processar_dados_raw(dados_api, produto,colunas):
    dados = pd.DataFrame(dados_api.get(produto, []))
    colunas_desejadas = [col for col in colunas if col in dados.columns]
    filtrados = dados[colunas_desejadas]
    return filtrados
