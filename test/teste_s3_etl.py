import boto3

BUCKET_NAME = "NOME DO SEU BUCKET"
REGION = "SUA REGIÃO AWS"
s3 = boto3.client("s3", region_name=REGION)

resposta = s3.list_objects_v2(
    Bucket=BUCKET_NAME,
    Prefix="gold/",
    MaxKeys=10
)

for arquivo in resposta.get("Contents", []):
    print(arquivo["Key"])