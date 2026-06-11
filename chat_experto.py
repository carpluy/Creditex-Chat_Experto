import pandas as pd
import chromadb
import anthropic
import streamlit as st

# ─────────────────────────────────────────
# 1. CARGAR Y VECTORIZAR LA DATA
# ─────────────────────────────────────────
@st.cache_resource
def cargar_base_conocimiento():
    df = pd.read_excel("historial_creditex.xlsx")

    # Convertir cada fila en un texto descriptivo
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

    # Crear base de datos vectorial en memoria
    client_db = chromadb.Client()
    
    # Eliminar colección si ya existe
    try:
        client_db.delete_collection("creditex")
    except:
        pass
    
    collection = client_db.create_collection("creditex")
    collection.add(
        documents=textos,
        ids=[str(i) for i in range(len(textos))]
    )

    return collection, df

# ─────────────────────────────────────────
# 2. FUNCIÓN PRINCIPAL DEL CHAT
# ─────────────────────────────────────────
def consultar_experto(pregunta, collection):
    # Buscar los 6 registros más similares a la pregunta
    resultados = collection.query(
        query_texts=[pregunta],
        n_results=6
    )
    contexto = "\n\n".join(resultados["documents"][0])

    # Llamar a Claude con el contexto recuperado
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
    collection, df = cargar_base_conocimiento()

# Panel lateral con estadísticas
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

# Mostrar historial
for msg in st.session_state.mensajes:
    with st.chat_message(msg["rol"]):
        st.write(msg["contenido"])

# Input del usuario
pregunta_default = st.session_state.pop("pregunta_ejemplo", "")
pregunta = st.chat_input("Consulta sobre un pedido o falla...")

if pregunta or pregunta_default:
    consulta = pregunta or pregunta_default

    # Mostrar pregunta del usuario
    with st.chat_message("user"):
        st.write(consulta)
    st.session_state.mensajes.append({"rol": "user", "contenido": consulta})

    # Generar y mostrar respuesta
    with st.chat_message("assistant"):
        with st.spinner("Consultando historial y analizando..."):
            respuesta = consultar_experto(consulta, collection)
        st.write(respuesta)
    st.session_state.mensajes.append({"rol": "assistant", "contenido": respuesta})
