import pandas as pd
import random

random.seed(42)

clientes = ["Cliente_Colombia_A", "Cliente_USA_B", "Cliente_Europa_C", "Cliente_Peru_D", "Cliente_Brasil_E"]
tipos_tela = ["Popelina 40/1", "Gabardina 20/2", "Denim 10/1", "Pique 30/1", "Saten 60/2"]
peines = ["Peine_120", "Peine_100", "Peine_80", "Peine_140"]
fallas = ["Revirado", "Corrida de hilo", "Mancha de aceite", "Trama floja", "Rotura de urdimbre", "Sin falla"]
causas = [
    "Tensión de urdimbre incorrecta",
    "Humedad fuera de rango (>70%)",
    "Velocidad excesiva del telar",
    "Hilo con título fuera de tolerancia",
    "Peine sucio o dañado",
    "Configuración incorrecta del pasador",
    "Sin causa detectada"
]
recomendaciones = [
    "Reducir velocidad a 450 RPM y verificar tensión",
    "Controlar humedad entre 60-65% antes de tejer",
    "Limpiar peine cada 8 horas de producción",
    "Verificar título del hilo en laboratorio antes de iniciar",
    "Revisar configuración del pasador según ficha técnica del cliente",
    "Aumentar temperatura de la sala a 22°C",
    "Proceder con configuración estándar"
]

registros = []
for i in range(120):
    cliente = random.choice(clientes)
    falla = random.choice(fallas)
    causa_idx = random.randint(0, len(causas)-1)
    registros.append({
        "pedido_id": f"PED-2023-{1000+i}",
        "cliente": cliente,
        "tipo_tela": random.choice(tipos_tela),
        "peine": random.choice(peines),
        "velocidad_telar_rpm": random.randint(380, 520),
        "titulo_hilo": random.choice(["40/1", "20/2", "30/1", "60/2", "10/1"]),
        "humedad_sala_pct": round(random.uniform(55, 78), 1),
        "temperatura_sala_c": round(random.uniform(18, 26), 1),
        "metros_producidos": random.randint(500, 5000),
        "falla_detectada": falla,
        "causa": causas[causa_idx],
        "recomendacion": recomendaciones[causa_idx],
        "cliente_sensible_revirado": "SI" if "Colombia" in cliente or "Europa" in cliente else "NO",
        "resultado": random.choice(["Aprobado", "Reprocesado", "Rechazado"])
    })

df = pd.DataFrame(registros)
df.to_excel("/home/claude/historial_creditex.xlsx", index=False)
print(f"Excel creado con {len(df)} registros")
print(df.head(3).to_string())
