# RealTime — Pipeline de Dados e Dashboard Analítico

## Sobre o projeto

Projeto de Engenharia e Análise de Dados que implementa um pipeline automatizado para extração, processamento, armazenamento e visualização de dados de produtos utilizando serviços AWS, Python e PostgreSQL.

A fonte de dados utilizada é a API pública DummyJSON.

## Arquitetura

1. **Amazon EventBridge:** agenda a execução do produtor a cada 5 minutos.
2. **AWS Lambda — Produtor:** consulta a API DummyJSON e envia os dados para o Amazon SQS.
3. **Amazon SQS:** atua como intermediário no fluxo de mensagens.
4. **AWS Lambda — Consumidor:** recebe os dados e armazena os arquivos JSON na camada RAW do Amazon S3.
5. **AWS Lambda — Transformador:** realiza a transformação dos dados e grava os resultados na camada GOLD.
6. **Python ETL:** extrai os arquivos GOLD e carrega os dados no PostgreSQL.
7. **Windows Task Scheduler:** automatiza a execução local do ETL.
8. **Streamlit:** disponibiliza um dashboard analítico com atualização automática.

## Diagrama
![alt text](diagrama.png)
### Resumo do fluxo em linhas
API DummyJSON
    ↓
Amazon EventBridge (agendamento)
    ↓
**AWS Lambda Produtor** (IAM Role)
    ↓
Amazon SQS (broker)
    ↓
**AWS Lambda Consumidor** (IAM Role)
    ↓
**Amazon S3** — RAW
    ↓
Evento S3 ObjectCreated:Put
    ↓
**AWS Lambda Transformador** (IAM Role)
    ↓
**Amazon S3** — GOLD
    ↓
Windows Task Scheduler
    ↓
**Python ETL + Boto3**
    ↓
Validação de qualidade dos dados
    ↓
**PostgreSQL**
    ↓
Streamlit + Plotly
    ↓
**Dashboard analítico**

## Tecnologias utilizadas

- Python
- Pandas
- PostgreSQL
- Amazon S3
- AWS Lambda
- Amazon SQS
- Amazon EventBridge
- Streamlit
- Plotly
- Boto3
- Git e GitHub

## Funcionalidades

- Extração automatizada de dados via API.
- Processamento e transformação de dados.
- Organização em camadas RAW e GOLD.
- Armazenamento analítico em PostgreSQL.
- Controle de arquivos já processados.
- Validação de qualidade dos dados.
- Dashboard com indicadores e gráficos.
- Monitoramento do processo ETL.

## Indicadores do dashboard

- Quantidade de produtos.
- Preço médio dos produtos.
- Percentual médio de desconto.
- Avaliação média dos produtos.
- Distribuição por categoria.
- Histórico de preços médios por snapshot.

## Como executar localmente

1. Clone o repositório.
2. Crie um ambiente virtual Python.
3. Instale as dependências com `pip install -r requirements.txt`.
4. Configure as variáveis de ambiente usando `.env.example` como referência.
5. Configure suas credenciais AWS localmente.
6. Prepare o banco PostgreSQL e as tabelas necessárias.
7. Execute o ETL("python src\4-etl_postgres\etl.py").
8. Inicie o dashboard com `streamlit run src\4-etl_postgres\dashboard.py`.

## Dashboard criado
### Aba Dashboard com Filtros
![alt text](dashboard.png)
![alt text](dashboard2.png)
### Aba de Monitoramento
![alt text](monitoramento.png)
### Aba Histórico
![alt text](historico.png)
## Fonte de dados

API pública: https://dummyjson.com/products

**Observação:** os dados representam snapshots periódicos de um catálogo de produtos. Não representam transações reais de vendas.

## Autor

Projeto desenvolvido para fins de aprendizado e demonstração de competências em Engenharia e Análise de Dados.