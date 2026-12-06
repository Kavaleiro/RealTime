import json
import boto3
import base64
import os
from datetime import datetime, timezone

# Clientes dos serviços AWS
s3 = boto3.client("s3")

# Variáveis de ambiente
BUCKET_NAME = os.environ["BUCKET_NAME"]

def lambda_handler(event, context):
    for record in event['Records']:
        # Decodifica o registro do sqs
        body = record['body']
        data = json.loads(body)
        
        # Obtém a data atual para criar partições
        now = datetime.now(timezone.utc)
        year = now.year
        month = f"{now.month:02d}"
        day = f"{now.day:02d}"

        # Cria um nome de arquivo único com partições year, month, day
        file_name = f"raw/year={year}/month={month}/day={day}/produto_data{now.isoformat()}.json"
        
        # Salva o dado no bucket S3
        s3.put_object(
            Bucket=BUCKET_NAME,
            Key=file_name,
            Body=json.dumps(data)
        )
    
    return{
        'statusCode': 200,
        'body': json.dumps('Dados salvos no S3 com sucesso!!!')
    }