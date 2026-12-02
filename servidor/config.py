# Configuración del servidor Tlaloc. Es lo único que normalmente se cambia.

PUERTO_WEB = 5050      # el 5000 lo ocupa AirPlay en macOS
PUERTO_MQTT = 1883     # broker MQTT que prende el propio servidor (el ESP32 se conecta aquí)

# MySQL (usuario y contraseña los crea schema.sql)
MYSQL = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "tlaloc",
    "password": "tlaloc_2026",
    "database": "tlaloc",
}
# Si MySQL no responde (por ejemplo, aún no corres schema.sql), usar un archivo SQLite para poder probar.
SQLITE_SI_FALLA_MYSQL = True
SQLITE_ARCHIVO = "tlaloc_prueba.db"

# Tanques de la maqueta
TANQUES = {
    "t1": {"nombre": "Service water", "corto": "Service", "capacidad_l": 2.26, "tipo": "sv"},
    "t2": {"nombre": "Rain collection", "corto": "Rain", "capacidad_l": 2.26, "tipo": "rn"},
    "t3": {"nombre": "Filtered rain", "corto": "Filtered", "capacidad_l": 2.26, "tipo": "rn"},
}

# Caudal aproximado de cada bomba. Solo se usa para estimar tiempos.
# 120 L/h = 2 L/min a 5 V, pero el TIP120 se queda con ~1 V → ~4 V en la bomba → ~1.6 L/min (medirlo con F1/F2).
CAUDAL_BOMBA_LMIN = 1.6

# Cada cuántos segundos se guarda una fila en la tabla lecturas
GUARDAR_CADA_S = 10
# Si el ESP32 no manda nada en este tiempo, se marca offline
OFFLINE_DESPUES_S = 20
# Evaluación de un lote en T3: esperar a que se asiente el agua y luego promediar.
# Las bombas sumergidas meten corriente al agua y las sondas de pH marcan ~1.5 menos mientras corren
# y unos minutos después (medido 29-nov: 6.9 → 5.3, tarda >2 min en volver). Por eso se evalúa solo
# con TODAS las bombas apagadas y EVAL_ESPERA_S después de que se apagó la última.
EVAL_ESPERA_S = 180
EVAL_VENTANA_S = 20
EVAL_MIN_MUESTRAS = 3
# Fuga sospechada: el nivel baja al menos esto en VENTANA con todas las bombas apagadas
FUGA_LITROS = 0.3
FUGA_VENTANA_H = 2

# Bot de Telegram: pega aquí el token que te da @BotFather. Vacío = bot apagado.
TELEGRAM_TOKEN = ""
