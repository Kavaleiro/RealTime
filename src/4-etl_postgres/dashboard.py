import os
import psycopg
import pandas as pd
import streamlit as st
import plotly.express as px

from io import BytesIO
from datetime import datetime
from streamlit_autorefresh import st_autorefresh
from pathlib import Path
from dotenv import load_dotenv

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
load_dotenv(RAIZ_PROJETO / "keys" / ".env")

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": os.getenv("DB_PORT"),
    "dbname": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD")
}

st.set_page_config(
    page_title="Dashboard",
    layout="wide"
)
#ATUALIZAÇÃO
if st.sidebar.button("Atualizar dados"):
    st.cache_data.clear()
    st.rerun()

# Atualiza a cada minuto desejado -> {MIN}
MINUTO = 5
contador_atualizacao = st_autorefresh(
    interval=(MINUTO  * 60) * 1000,
    key="dashboard_refresh"
)
ultima_atualizacao_tela = datetime.now().astimezone()


aba_dashboard, aba_monitoramento, aba_historico = st.tabs([
    "Dashboard",
    "Monitoramento",
    "Histórico"
])

with aba_dashboard:
    #CONSULTA POSTGRES
    @st.cache_data(ttl=60)
    def carregar_dados():
        with psycopg.connect(**DB_CONFIG) as conexao:

            query = """
                SELECT DISTINCT ON (id)
                    id,
                    title,
                    category,
                    price,
                    discount_percentage,
                    price_with_discount,
                    rating,
                    processing_date,
                    snapshot_id
                FROM produtos
                ORDER BY id, processing_date DESC;
            """
            query_historico = """
                SELECT
                    snapshot_id,
                    MIN(processing_date) AS snapshot_date,
                    category,
                    COUNT(DISTINCT id) AS total_produtos,
                    AVG(price) AS preco_medio,
                    AVG(discount_percentage) AS desconto_medio,
                    AVG(rating) AS avaliacao_media
                FROM produtos
                WHERE snapshot_id IS NOT NULL
                GROUP BY snapshot_id, category
                ORDER BY snapshot_date;
            """
            df_atual = pd.read_sql_query(query, conexao)
            df_historico = pd.read_sql_query(query_historico, conexao)


            return df_atual, df_historico

    #CARREGAR DADOS
    st.title("DASHBOARD DE PRODUTOS")
    st.caption("Análise do catálogo de produtos — AWS + PostgreSQL")

    try:
        df, historico = carregar_dados()

        if df.empty:
            st.warning("Não existem produtos cadastrados.")
            st.stop()

    except Exception as erro:
        st.error(f"Erro ao consultar PostgreSQL: {erro}")
        st.stop()

    # Última coleta registrada no banco
    ultima_coleta = pd.to_datetime(
        df["processing_date"],
        utc=True).max()

    ultima_coleta = ultima_coleta.tz_convert(
        "America/Recife")

    st.caption(
        f"Última atualização da tela: "
        f"{ultima_atualizacao_tela.strftime('%d/%m/%Y %H:%M:%S')}")

    st.caption(
        f"Última coleta disponível: "
        f"{ultima_coleta.strftime('%d/%m/%Y %H:%M:%S')}")

    #FILTROS
    st.sidebar.header("Filtros")

    categorias = sorted(df["category"].dropna().unique())

    categorias_selecionadas = st.sidebar.multiselect(
        "Categorias",
        options=categorias,
        default=categorias
    )

    preco_min = float(df["price"].min())
    preco_max = float(df["price"].max())

    faixa_preco = st.sidebar.slider(
        "Faixa de preço ($)",
        min_value=0.0,
        max_value=preco_max,
        value=(preco_min, preco_max),
        step=50.0
    )

    avaliacao_minima = st.sidebar.slider(
        "Avaliação mínima",
        min_value=0.0,
        max_value=5.0,
        value=0.0,
        step=0.5
    )

    df_filtrado = df[
        (df["category"].isin(categorias_selecionadas)) &
        (df["price"].between(faixa_preco[0], faixa_preco[1])) &
        (df["rating"] >= avaliacao_minima)
    ].copy()

    #INDICADORES
    st.subheader("Indicadores do catálogo atual")
    if df_filtrado.empty:
        st.warning("Nenhum produto encontrado com os filtros selecionados.")

    else:
        total_produtos = df_filtrado["id"].nunique()
        preco_medio = df_filtrado["price"].mean()
        desconto_medio = df_filtrado["discount_percentage"].mean()
        avaliacao_media = df_filtrado["rating"].mean()

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total de produtos", total_produtos)
        col2.metric("Preço médio", f"$ {preco_medio:,.2f}")
        col3.metric("Desconto médio", f"{desconto_medio:.2f}%")
        col4.metric("Avaliação média", f"{avaliacao_media:.2f}")


    #GRÁFICOS CATÁLOGO ATUAL
    st.divider()
    st.subheader("Análise do catálogo atual")
    if not df_filtrado.empty:
        col1, col2 = st.columns(2)
        with col1:

            categoria = (df_filtrado.groupby("category")
                .size()
                .reset_index(name="quantidade")
            )
            fig_categoria = px.bar(
                categoria,
                x="category",
                y="quantidade",
                color="category",
                text="quantidade",
                title="Produtos por categoria",
                labels={
                    "category": "Categoria",
                    "quantidade": "Produtos"
                }
            )
            st.plotly_chart(fig_categoria, use_container_width=True)

        with col2:
            mais_caros = (df_filtrado.nlargest(5, "price").sort_values("price", ascending=True).copy())
            mais_caros["preco_fmt"] = mais_caros["price"].map(lambda v: f"$ {v:,.2f}")
            
            fig_precos = px.bar(
                mais_caros,
                x="price",
                y="title",
                color="category",
                text="preco_fmt",
                title="top 5 mais caros",
                orientation="h",
                labels={
                    "title": "Produto ",
                    "price": "Preço($) ",
                    "category": "Categoria ",
                    "preco_fmt": "Preço"})

            fig_precos.update_traces(textposition="inside")
            fig_precos.update_layout()
            st.plotly_chart(fig_precos, use_container_width=True)

    #ANÁLISE HISTÓRICA
    st.divider()
    st.subheader("Evolução histórica dos preços")
    if historico.empty:
        st.info(
            "Ainda não existem snapshots identificados. "
            "Execute novas coletas e o ETL para gerar o histórico."
        )
    else:
        # Considera somente as categorias selecionadas
        historico_filtrado = historico[
            historico["category"].isin(categorias_selecionadas)
        ].copy()

        if historico_filtrado.empty:
            st.info("Não há histórico para as categorias selecionadas.")
        else:
            # Preço médio geral por snapshot
            evolucao = (
                historico_filtrado
                .groupby(["snapshot_id", "snapshot_date"], as_index=False)
                .agg(
                    preco_medio=("preco_medio", "mean"),
                    total_produtos=("total_produtos", "sum")
                )
                .sort_values("snapshot_date")
            )

            fig_historico = px.line(
                evolucao,
                x="snapshot_date",
                y="preco_medio",
                markers=True,
                title="Evolução do preço médio por coleta",
                labels={
                    "snapshot_date": "Data da coleta",
                    "preco_medio": "Preço médio ($)"
                },
                hover_data={
                    "snapshot_id": True,
                    "total_produtos": True
                }
            )

            st.plotly_chart(
                fig_historico,
                use_container_width=True
            )
            # Evolução por categoria
            fig_categoria_historico = px.line(
                historico_filtrado,
                x="snapshot_date",
                y="preco_medio",
                color="category",
                markers=True,
                title="Evolução do preço médio por categoria",
                labels={
                    "snapshot_date": "Data da coleta",
                    "preco_medio": "Preço médio ($)",
                    "category": "Categoria"
                }
            )

            st.plotly_chart(
                fig_categoria_historico,
                use_container_width=True
            )
#
#2-SEGUNDA ABA
with aba_monitoramento:

    st.title("Monitoramento do ETL")
    conn = psycopg.connect(**DB_CONFIG)

    resumo = pd.read_sql_query("""
        SELECT
            COUNT(*) AS arquivos_processados,
            COALESCE(SUM(quantidade_registros), 0)
                AS total_registros,
            MAX(data_processamento) AS ultima_execucao
        FROM etl_arquivos
    """, conn)

    historico_etl = pd.read_sql_query("""
        SELECT
            arquivo_s3,
            quantidade_registros,
            data_processamento
        FROM etl_arquivos
        ORDER BY data_processamento DESC
        LIMIT 10
    """, conn)
    st.subheader("Erros de qualidade")

    #Erros de validação
    caminho_log = (Path(__file__).resolve().parents[2]/ "logs"/ "qualidade_etl.log")

    if caminho_log.exists():

        with open(caminho_log, "r", encoding="utf-8") as arquivo:
            linhas = arquivo.readlines()

        erros = [
            linha.strip()
            for linha in linhas
            if "ERROR" in linha
        ]

        st.metric("Ocorrências de erro", len(erros))

        if erros:
            st.error("Foram encontrados erros de validação.")

            st.code("\n".join(erros[-20:]))

        else:
            st.success("Nenhum erro registrado no log.")

    else:
        st.info("Arquivo de log ainda não encontrado.")
    #FIM
    conn.close()

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Arquivos processados",
        int(resumo.iloc[0]["arquivos_processados"])
    )

    col2.metric(
        "Registros carregados",
        int(resumo.iloc[0]["total_registros"])
    )

    ultima = resumo.iloc[0]["ultima_execucao"]

    col3.metric(
        "Última execução",
        ultima.strftime("%d/%m/%Y %H:%M:%S")
        if pd.notna(ultima) else "Sem execução"
    )

    st.subheader("Histórico de processamento")
    st.dataframe(
        historico_etl,
        use_container_width=True,
        hide_index=True
    )

with aba_historico:
    st.title("Catálogo e Histórico de produtos")

    st.divider()

    st.subheader("Catálogo de produtos")
    st.dataframe(
        df.sort_values("price", ascending=False),
        use_container_width=True, hide_index=True)
    

    #DOWNLOAD DOS ARQUIVOS
    st.sidebar.header("Baixar arquivos")
    dados_csv = df.to_csv(index=False, sep=";" , decimal=",").encode("utf-8-sig")
    
    bf = BytesIO()
    df_excel = df.copy()
    df_excel["processing_date"] = pd.to_datetime(df_excel["processing_date"]).dt.tz_localize(None)
    with pd.ExcelWriter(bf, engine="openpyxl") as writer:
        df_excel.to_excel(writer, index=False, sheet_name="Catalogo")

    col_csv, col_excel = st.sidebar.columns(2)
    #CSV
    with col_csv:
        st.download_button(
            label="CSV",
            data=dados_csv,
            file_name="catalogo_produtos.csv",
            mime="text/csv",
            use_container_width=True)
    #EXCEL
    with col_excel:
        st.download_button(
            label="Excel",
            data=bf.getvalue(),
            file_name="catalogo_produtos.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True)

    
    st.divider()
    st.subheader("Histórico das coletas")
    if historico.empty:
        st.info("Ainda não existem snapshots identificados.")
    else:
        st.dataframe(
            historico_filtrado.sort_values("snapshot_date",ascending=False),
            use_container_width=True,hide_index=True)