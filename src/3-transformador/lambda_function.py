import json
import boto3
import os

from urllib.parse import unquote_plus
#função criada
from processa_dados_gold import processar_dados_gold

s3 = boto3.client("s3")

BUCKET_NAME = os.environ["BUCKET_NAME"]

def lambda_handler(event, context):

    for record in event["Records"]:

        # Identifica o arquivo que chegou ao S3
        bucket = record["s3"]["bucket"]["name"]
        key = unquote_plus(record["s3"]["object"]["key"])

        # Lê o arquivo JSON da pasta raw
        response = s3.get_object(
            Bucket=bucket,
            Key=key
        )

        dados = json.loads(
            response["Body"].read().decode("utf-8")
        )

        # Aplica as transformações
        dados_tratados = processar_dados_gold(dados)

        # Mantém a estrutura de pastas, trocando raw por gold
        chave_gold = key.replace("raw/", "gold/", 1)

        # Salva os dados tratados no S3
        s3.put_object(
            Bucket=BUCKET_NAME,
            Key=chave_gold,
            Body=json.dumps(
                dados_tratados,
                ensure_ascii=False
            ),
            ContentType="application/json"
        )

        print(f"Arquivo processado: {key}")
        print(f"Arquivo salvo: {chave_gold}")
        print(f"Produtos processados: {len(dados_tratados)}")

    return {
        "statusCode": 200,
        "body": json.dumps(
            "Transformação concluída com sucesso!"
        )
    }