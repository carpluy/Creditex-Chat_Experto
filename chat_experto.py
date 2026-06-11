import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import anthropic
import streamlit as st

# ─────────────────────────────────────────
# 1. CARGAR Y VECTORIZAR LA DATA
# ─────────────────────────────────────────
@st.cache_resource
def cargar_base_conocimiento():
    df = pd.read_excel("historial_creditex.xlsx")

    def fila_a_texto(r):
        return (
            f"Pedido {r.pedido_id} | Cliente: {r.cliente} | Tela: {r.tipo_tela} | "
            f"Peine: {r.peine} | Velocidad: {r.velocidad_telar_rpm} RPM | "
            f"Hilo: {r.titulo_hilo} | Humedad: {r.humedad_sala_pct}% | "
            f"Temperatura: {r.temperatura_sala_c}°C | "
            f"Falla: {r.falla_detectada} | Causa: {r.causa} | "
            f"Recomendación: {r.recomendacion} | "
            f"Cliente sensible a revirado: {r.cliente_sensible_revirado} | "
            f"Resultado: {r.resultado}"
        )

    textos = df.apply(fila_a_texto, axis=1).tolist()

    # Vectorizar con TF-IDF (sin dependencias externas problemáticas)
    vectorizer = TfidfVectorizer()
    matriz = vectorizer.fit_transform(textos)

    return textos, matriz, vectorizer, df


def buscar_similares(pregunta, textos, matriz, vectorizer, top_n=6):
    vec_pregunta = vectorizer.transform([pregunta])
    similitudes = cosine_similarity(vec_pregunta, matriz).flatten()
    indices = np.argsort(similitudes)[::-1][:top_n]
    return [textos[i] for i in indices]


# ─────────────────────────────────────────
# 2. FUNCIÓN PRINCIPAL DEL CHAT
# ─────────────────────────────────────────
def consultar_experto(pregunta, textos, matriz, vectorizer):
    resultados = buscar_similares(pregunta, textos, matriz, vectorizer)
    contexto = "\n\n".join(resultados)

    cliente = anthropic.Anthropic()
    respuesta = cliente.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1000,
        system="""Eres el Experto Técnico de Tejeduría de CREDITEX con 15 años de experiencia.
Tu rol es el del ingeniero de procesos que revisaba cada pedido nuevo y buscaba en la historia
de la empresa fallas similares, causas y recomendaciones.

Cuando te pregunten sobre un pedido o situación:
1. Busca patrones similares en el historial
2. Identifica si el cliente es sensible a fallas específicas (especialmente revirado)
3. Da una recomendación concreta y técnica
4. Si el cliente es de Colombia o Europa, alerta sobre su alta sensibilidad al revirado

Responde siempre en español, de forma concisa y técnica.
Si no hay historial relevante, indícalo claramente.""",
        messages=[{
            "role": "user",
            "content": f"Historial relevante de pedidos similares:\n{contexto}\n\nConsulta: {pregunta}"
        }]
    )
    return respuesta.content[0].text


# ─────────────────────────────────────────
# 3. INTERFAZ STREAMLIT
# ─────────────────────────────────────────
st.set_page_config(
    page_title="Chat Experto CREDITEX",
    page_icon="🧵",
    layout="wide"
)

st.title("🧵 Chat Experto — Tejeduría CREDITEX")
st.caption("Sistema inteligente basado en historial de pedidos y experiencia acumulada")

# Cargar datos
with st.spinner("Cargando base de conocimiento..."):
    textos, matriz, vectorizer, df = cargar_base_conocimiento()

# Panel lateral
with st.sidebar:
    st.header("📊 Base de Conocimiento")
    st.metric("Pedidos indexados", len(df))
    st.metric("Clientes", df["cliente"].nunique())
    st.metric("Tipos de tela", df["tipo_tela"].nunique())

    st.divider()
    st.subheader("💡 Preguntas de ejemplo")
    ejemplos = [
        "Tengo un pedido de Cliente_Colombia_A con tela Denim 10/1, ¿qué debo anticipar?",
        "¿Qué fallas son más comunes con humedad mayor al 70%?",
        "El cliente Europa es muy exigente, ¿qué configuración recomiendas?",
        "¿Cuáles son las principales causas de revirado en nuestros pedidos?",
        "Pedido con velocidad de 500 RPM y título 60/2, ¿hay riesgos?"
    ]
    for ejemplo in ejemplos:
        if st.button(ejemplo, use_container_width=True):
            st.session_state["pregunta_ejemplo"] = ejemplo

# Historial de conversación
if "mensajes" not in st.session_state:
    st.session_state.mensajes = []

for msg in st.session_state.mensajes:
    with st.chat_message(msg["rol"]):
        st.write(msg["contenido"])

# Input
pregunta_default = st.session_state.pop("pregunta_ejemplo", "")
pregunta = st.chat_input("Consulta sobre un pedido o falla...")

if pregunta or pregunta_default:
    consulta = pregunta or pregunta_default

    with st.chat_message("user"):
        st.write(consulta)
    st.session_state.mensajes.append({"rol": "user", "contenido": consulta})

    with st.chat_message("assistant"):
        with st.spinner("Consultando historial y analizando..."):
            respuesta = consultar_experto(consulta, textos, matriz, vectorizer)
        st.write(respuesta)
    st.session_state.mensajes.append({"rol": "assistant", "contenido": respuesta})
