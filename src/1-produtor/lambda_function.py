import requests
import json
import boto3
from processa_dados import processar_dados_raw

#Configurações da API
produtos = "products"
URL = f"https://dummyjson.com/{produtos}"
headers = {"accept": "application/json"}

#Configuração SQS
QUEUE_NAME = "NOME DA FILA"
REGION = "SUA REGIÃO"

sqs_client = boto3.client('sqs', region_name=REGION)

#Colunas que serão salvas
colunas = ['id', 'title','category', 'price', 'discountPercentage', 'rating']

def lambda_handler(event, context):
    response = requests.get(URL, headers=headers, params={"limit": 30}, timeout=30)
    response.raise_for_status()
    dados_json = response.json()

    #Processando os dados antes de mandar para a fila SQS
    dados_processados = processar_dados_raw(dados_json, produtos, colunas)

    dados = dados_processados.to_dict(orient='records')
    
    queue_url = sqs_client.get_queue_url(QueueName=QUEUE_NAME)['QueueUrl']

    sqs_client.send_message(
        QueueUrl=queue_url,
        MessageBody=json.dumps(dados)
    )

    return {
        'statusCode' : 200,
        'body' : json.dumps('Dados enviados ao SQS com sucesso!!!')
    }

