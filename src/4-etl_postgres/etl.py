import os
import boto3
import json
import psycopg
import logging

from decimal import Decimal
from pathlib import Path
from dotenv import load_dotenv
from datetime import datetime

# Raiz do projeto (RealTime), dois níveis acima de src/4-etl_postgres
RAIZ_PROJETO = Path(__file__).resolve().parents[2]

load_dotenv(RAIZ_PROJETO / "keys" / ".env")

# Configurações AWS
BUCKET_NAME = os.getenv("S3_BUCKET")
REGION = os.getenv("AWS_DEFAULT_REGION", "us-east-1")

if not BUCKET_NAME:
    raise ValueError("Variável S3_BUCKET não configurada no arquivo keys/.env")

#CONFIGURAÇÃO DOS LOGS
logging.basicConfig(
    filename=RAIZ_PROJETO / "logs" / "qualidade_etl.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8")

# Reduz o ruído do botocore/boto3 no log do ETL
logging.getLogger("botocore").setLevel(logging.WARNING)
logging.getLogger("boto3").setLevel(logging.WARNING)

# Parâmetros de conexão
DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": os.getenv("DB_PORT"),
    "dbname": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD")
}

if not all(DB_CONFIG.values()):
    raise ValueError("Verifique as configurações do arquivo")

# Cliente S3
s3 = boto3.client("s3", region_name=REGION)

#EXTRAÇÃO DO S3
def listar_arquivos_s3():
    paginator = s3.get_paginator("list_objects_v2")

    for pagina in paginator.paginate(
        Bucket=BUCKET_NAME,
        Prefix="gold/"
    ):
        for arquivo in pagina.get("Contents", []):
            chave = arquivo["Key"]

            if chave.endswith(".json") and not chave.startswith("gold/teste/"):
                yield chave

def extrair_arquivo_s3(chave):
    resposta = s3.get_object(
        Bucket=BUCKET_NAME,
        Key=chave)

    conteudo = resposta["Body"].read().decode("utf-8")
    return json.loads(conteudo)

#3-CONEXÃO COM POSTGRES
def carregar_postgres(chave, produtos):
    with psycopg.connect(**DB_CONFIG) as conexao:

        with conexao.cursor() as cursor:
            # Verifica se o arquivo já foi importado
            cursor.execute(
                """
                SELECT 1
                FROM etl_arquivos
                WHERE arquivo_s3 = %s
                """,
                (chave,))

            if cursor.fetchone():
                print(f"Arquivo já processado: {chave}")
                return False

            # Prepara os registros
            registros = [
                (
                    produto["id"],
                    produto["title"],
                    produto["category"],
                    Decimal(str(produto["price"])),
                    Decimal(str(produto["discount_percentage"])),
                    Decimal(str(produto["discount_amount"])),
                    Decimal(str(produto["price_with_discount"])),
                    Decimal(str(produto["rating"])),
                    produto["processing_date"],
                    chave
                )
                for produto in produtos
            ]

            # Insere os produtos
            cursor.executemany(
                """
                INSERT INTO produtos (
                    id,
                    title,
                    category,
                    price,
                    discount_percentage,
                    discount_amount,
                    price_with_discount,
                    rating,
                    processing_date,
                    snapshot_id
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                registros)

            # Registra o arquivo como processado
            cursor.execute(
                """
                INSERT INTO etl_arquivos (
                    arquivo_s3,
                    quantidade_registros
                )
                VALUES (%s, %s)
                """,
                (chave, len(registros))
            )

    # O contexto da conexão confirma a transação
    print(f"Arquivo carregado: {chave}")
    print(f"Registros inseridos: {len(produtos)}")

    return True

#VALIDAÇÃO DA QUALIDADE DOS DADOS

def validar_produtos(produtos):
    erros = []
    ids_encontrados = set()

    for indice, produto in enumerate(produtos):
        linha = indice + 1
        #Campos obrigatórios
        campos = ["id", "title", "category",
                  "price", "discount_percentage",
                  "discount_amount", "price_with_discount",
                  "rating", "processing_date"]
        for campo in campos:
            if campo not in produto or produto[campo] is None:
                erros.append(
                    f"Linha {linha}: campo {campo} ausente ou nulo")
        if any(
            campo not in produto or produto[campo] is None
            for campo in campos
        ):
            continue

        #Validar ID
        try:
            identificador = int(produto["id"])
            if identificador <= 0:
                raise ValueError()

            if identificador in ids_encontrados:
                erros.append(
                    f"Linha {linha}: ID duplicado {identificador}")
            ids_encontrados.add(identificador)

        except (ValueError, TypeError):
            erros.append(f"Linha {linha}: ID inválido")

        #Validar campos de texto
        for campo in ["title", "category"]:
            if not isinstance(produto[campo], str) or not produto[campo].strip():
                erros.append(f"Linha {linha}: {campo} inválido")

        #Validar valores numéricos
        try:
            preco = Decimal(str(produto["price"]))
            desconto = Decimal(str(produto["discount_percentage"]))
            valor_desconto = Decimal(str(produto["discount_amount"]))
            preco_final = Decimal(str(produto["price_with_discount"]))
            rating = Decimal(str(produto["rating"]))

            valores = [
                preco, desconto, valor_desconto,
                preco_final, rating]

            if not all(valor.is_finite() for valor in valores):
                raise ValueError()
            if preco < 0:
                erros.append(f"Linha {linha}: preço negativo")

            if not Decimal("0") <= desconto <= Decimal("100"):
                erros.append(f"Linha {linha}: desconto inválido")

            if valor_desconto < 0 or preco_final < 0:
                erros.append(f"Linha {linha}: valor monetário negativo")

            if not Decimal("0") <= rating <= Decimal("5"):
                erros.append(f"Linha {linha}: avaliação inválida")

            #Consistência dos cálculos
            desconto_calculado = preco * desconto / Decimal("100")
            preco_calculado = preco - desconto_calculado

            if abs(valor_desconto - desconto_calculado) > Decimal("0.02"):
                erros.append(f"Linha {linha}: valor do desconto inconsistente")

            if abs(preco_final - preco_calculado) > Decimal("0.02"):
                erros.append(f"Linha {linha}: preço final inconsistente")

        except (ValueError, TypeError, ArithmeticError):
            erros.append(f"Linha {linha}: campo numérico inválido")

        #Validar data
        try:
            data = datetime.fromisoformat(
                produto["processing_date"].replace("Z", "+00:00"))

            if data.tzinfo is None:
                erros.append(f"Linha {linha}: data sem fuso horário")

        except (ValueError, TypeError, AttributeError):
            erros.append(f"Linha {linha}: data de processamento inválida")
    return erros

#EXECUÇÃO DO ETL
def executar_etl():
    total_arquivos = 0
    total_registros = 0
    total_rejeitados = 0

    arquivos = listar_arquivos_s3()

    for chave in arquivos:
        print(f"\nProcessando: {chave}")

        try:
            produtos = extrair_arquivo_s3(chave)
            if not isinstance(produtos, list):
                raise ValueError("Formato JSON inválido")
            erros = validar_produtos(produtos)

            if erros:
                print(f"Arquivo rejeitado: {chave}")
                for erro in erros:
                    print(f"ERRO: {erro}")
                    logging.error("%s | %s", chave, erro)
                total_rejeitados += len(erros)
                continue

            logging.info(
                "Arquivo validado: %s | Registros: %s",
                chave,
                len(produtos))

            carregado = carregar_postgres(chave, produtos)

            if carregado:
                total_arquivos += 1
                total_registros += len(produtos)

        except Exception as erro:
            logging.exception(
                "Falha no processamento do arquivo %s",
                chave)
            print(f"Falha no arquivo: {erro}")

    print("\n========== RESULTADO DO ETL ==========")
    print(f"Arquivos importados: {total_arquivos}")
    print(f"Produtos inseridos: {total_registros}")
    print(f"Erros de validação: {total_rejeitados}")
    print("Processamento finalizado!")


if __name__ == "__main__":
    executar_etl()