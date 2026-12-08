import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from streamlit_autorefresh import st_autorefresh

# ==========================
# CONFIGURAÇÕES
# ==========================

USERNAME = st.secrets["USERNAME"]
AIO_KEY = st.secrets["AIO_KEY"]

headers = {
    "X-AIO-Key": AIO_KEY
}

LIMITE_HISTORICO = 500

# ==========================
# FUNÇÕES
# ==========================

def ler_feed(feed):
    url = f"https://io.adafruit.com/api/v2/{USERNAME}/feeds/{feed}/data?limit=1"

    try:
        resposta = requests.get(
            url,
            headers=headers,
            timeout=5
        )

        if resposta.status_code == 200:

            dados = resposta.json()

            if len(dados) > 0:
                return dados[0]["value"]

    except Exception:
        pass

    return "N/D"


def historico_feed(feed, limite=LIMITE_HISTORICO):

    url = (
        f"https://io.adafruit.com/api/v2/"
        f"{USERNAME}/feeds/{feed}/data?limit={limite}"
    )

    try:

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

            if feed != "alerta":
                df["value"] = pd.to_numeric(
                    df["value"],
                    errors="coerce"
                )

            df["created_at"] = (
                pd.to_datetime(
                    df["created_at"],
                    utc=True
                )
                .dt.tz_convert("America/Sao_Paulo")
            )

            # Ordem cronológica
            df = df.sort_values("created_at")

        return df

    except Exception:
        return pd.DataFrame()


# ==========================
# PÁGINA
# ==========================

st.set_page_config(
    page_title="Sistema de Monitoramento GLP",
    page_icon="📡",
    layout="wide"
)

st_autorefresh(
    interval=30000,
    key="refresh"
)

# ==========================
# LEITURA DOS ÚLTIMOS VALORES
# ==========================

peso = ler_feed("pesokg")
disponivel = ler_feed("utilizadopct")
alerta = ler_feed("alerta")

# ==========================
# LEITURA DOS HISTÓRICOS
# ==========================

df_peso = historico_feed(
    "pesokg",
    limite=LIMITE_HISTORICO
)
df_disponivel = historico_feed(
    "utilizadopct",
    limite=LIMITE_HISTORICO
)

df_alerta = historico_feed(
    "alerta",
    limite=LIMITE_HISTORICO
)

# ==========================
# CABEÇALHO
# ==========================

st.title("📡 Sistema de Monitoramento GLP")

col1, col2, col3 = st.columns(3)

with col1:

    try:
        st.metric(
            "⚖️ Peso",
            f"{float(peso):.2f} kg"
        )
    except:
        st.metric("⚖️ Peso", peso)

with col2:

    try:
        st.metric(
            "🛢️ Disponível",
            f"{float(disponivel):.2f} %"
        )
    except:
        st.metric(
            "🛢️ Disponível",
            disponivel
        )
with col3:
    st.metric(
        "🚨 Alerta",
        alerta
    )

st.success("Sistema Online ✅")

# ==========================
# ÚLTIMA ATUALIZAÇÃO
# ==========================

if not df_peso.empty:

    ultima = (
        df_peso["created_at"]
        .max()
        .strftime("%d/%m/%Y %H:%M:%S")
    )

    st.caption(
        f"🕒 Última atualização: {ultima}"
    )

st.divider()

# ==========================
# GRÁFICOS
# ==========================

col1, col2 = st.columns(2)

# --------------------------
# PESO
# --------------------------

with col1:

    if not df_peso.empty:

        fig_peso = px.line(
            df_peso,
            x="created_at",
            y="value",
            title="⚖️ Histórico de Peso"
        )

        fig_peso.update_layout(
            height=380,
            xaxis_title="Horário",
            yaxis_title="Peso (kg)"
        )

        st.plotly_chart(
            fig_peso,
            width="stretch"
        )

# --------------------------
# CONSUMO
# --------------------------

with col2:

    if not df_disponivel.empty:

        fig_disponivel = px.area(
            df_disponivel,
            x="created_at",
            y="value",
            title="🛢️ Histórico de GLP Disponível"
        )

        fig_disponivel.update_layout(
            height=380,
            xaxis_title="Horário",
            yaxis_title="GLP Disponível (%)"
        )

        st.plotly_chart(
            fig_disponivel,
            width="stretch"
        )
# ==========================
# TIMELINE DE ALERTAS
# ==========================

st.divider()

st.subheader(
    "🚨 Linha do Tempo de Alertas"
)

if not df_alerta.empty:

    mapa_cores = {
        "Normal": "#2ecc71",
        "Atenção": "#f1c40f",
        "Alerta": "#e74c3c"
    }

    fig_alerta = px.scatter(
        df_alerta,
        x="created_at",
        y=["Status"] * len(df_alerta),
        color="value",
        color_discrete_map=mapa_cores,
        title="Eventos de Status"
    )

    fig_alerta.update_layout(
        height=220,
        yaxis_title=""
    )

    st.plotly_chart(
        fig_alerta,
        width="stretch"
    )
# ==========================
# TABELA DE EVENTOS
# ==========================

if not df_alerta.empty:

    alertas_reais = df_alerta[
        df_alerta["value"] != "Normal"
    ]

    if not alertas_reais.empty:

        st.subheader(
            "📋 Histórico de Alertas"
        )

        tabela = (
            alertas_reais[
                ["created_at", "value"]
            ]
            .sort_values(
                "created_at",
                ascending=False
            )
            .rename(
                columns={
                    "created_at": "Horário",
                    "value": "Status"
                }
            )
        )

        st.dataframe(
            tabela,
            width="stretch",
            hide_index=True
        )