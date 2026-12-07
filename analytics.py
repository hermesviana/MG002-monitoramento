import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from streamlit_autorefresh import st_autorefresh

# CONFIGURAÇÃO
USERNAME = st.secrets["USERNAME"]
AIO_KEY = st.secrets["AIO_KEY"]

headers = {
    "X-AIO-Key": AIO_KEY
}

# FUNÇÃO PARA LER O ÚLTIMO VALOR
def ler_feed(feed):
    url = f"https://io.adafruit.com/api/v2/{USERNAME}/feeds/{feed}/data?limit=1"

    try:
        resposta = requests.get(url, headers=headers)

        if resposta.status_code == 200:
            dados = resposta.json()

            if len(dados) > 0:
                return dados[0]["value"]

    except Exception:
        pass

    return "N/D"


peso = ler_feed("pesokg")
utilizado = ler_feed("utilizadopct")
alerta = ler_feed("alerta")

def historico_feed(feed, limite=20):

    url = f"https://io.adafruit.com/api/v2/{USERNAME}/feeds/{feed}/data?limit={limite}"

    resposta = requests.get(
        url,
        headers=headers,
        timeout=5
    )

    if resposta.status_code != 200:
        return pd.DataFrame()

    dados = resposta.json()

    df = pd.DataFrame(dados)

    if not df.empty:
        df["value"] = pd.to_numeric(df["value"])
        df["created_at"] = pd.to_datetime(df["created_at"])

    return df

# INTERFACE
st.set_page_config(
    page_title="Projeto ADA",
    page_icon="📡",
    layout="wide"
)

st_autorefresh(
    interval=30000,
    key="refresh"
)

st.title("📡 Projeto ADA")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "⚖️ Peso",
        f"{float(peso):.2f} kg"
    )

with col2:
    st.metric(
        "💧 Utilizado",
        f"{float(utilizado):.2f} %"
    )

with col3:
    st.metric(
        "🚨 Alerta",
        alerta
    )

st.success("Sistema Online ✅")

st.divider()

df_utilizado = historico_feed("utilizadopct")

if not df_utilizado.empty:

    # Ajusta horário para São Paulo
    df_utilizado["created_at"] = (
        pd.to_datetime(df_utilizado["created_at"], utc=True)
        .dt.tz_convert("America/Sao_Paulo")
    )

    # Última atualização
    ultima_atualizacao = (
        df_utilizado["created_at"]
        .max()
        .strftime("%d/%m/%Y %H:%M:%S")
    )

    fig = px.line(
        df_utilizado.sort_values("created_at"),
        x="created_at",
        y="value",
        title="Histórico de Utilização"
    )

    fig.update_layout(
        height=350,
        xaxis_title="Horário",
        yaxis_title="Peso (kg)"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.caption(
        f"🕒 Última atualização: {ultima_atualizacao}"
    )