import os
import psycopg
from dotenv import load_dotenv
from pathlib import Path

# Localiza o arquivo .env
caminho_env = Path(__file__).parent / ".env"
# Carrega as variáveis
load_dotenv(dotenv_path=caminho_env)

# Verifica se a senha foi carregada
senha = os.getenv("DB_PASSWORD")
# Parâmetros de conexão
if not senha:
    raise ValueError("Senha do PostgreSQL não encontrada no arquivo .env")

try:
    conexao = psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=senha
    )

    print("Conexão com PostgreSQL realizada com sucesso!")

    conexao.close()

except Exception as erro:
    print(f"Erro na conexão: {erro}")