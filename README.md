# Tlaloc · agua de lluvia + agua de servicio con IoT

Maqueta de un sistema doméstico que junta agua de lluvia, la filtra, revisa su calidad y decide de qué tanque sale el agua de la casa: **lluvia filtrada** cuando cumple los criterios, o **agua de servicio** cuando no. Un ESP32 maneja sensores y bombas, un servidor guarda todo en MySQL y una página web (también en celular) muestra el estado y permite controlarlo.

> El agua de lluvia se usa solo para riego, WC y limpieza. **No es agua potable.**

![Home](docs/img/home.png)

## Entregables del proyecto

| | Archivo |
|---|---|
| 📘 **Booklet del proyecto** (documentación completa, 11 págs., inglés) | [`docs/Tlaloc-Booklet.pdf`](docs/Tlaloc-Booklet.pdf) |
| 📗 Booklet corto (versión anterior, 6 págs.) | [`ProjectBooklet.Tlaloc.pdf`](ProjectBooklet.Tlaloc.pdf) |
| 🎞️ **Diapositivas de la presentación final** | [`docs/Tlaloc-Pitch-Deck.pptx`](docs/Tlaloc-Pitch-Deck.pptx) · [PDF](docs/Tlaloc-Pitch-Deck.pdf) |
| 🎥 **Video de la presentación final** (sesión completa) | [Google Drive](https://drive.google.com/file/d/17_y2r6lqswphDLMfWSgoldzznCWbsvks/view?usp=sharing) · ver [Videos](#videos) |
| 🔌 **Circuito** (no hicimos PCB: diagrama de conexiones, tabla de pines, alimentación y armado) | [`docs/circuito/`](docs/circuito/) |
| 📄 **Manuales** del procesador y los sensores | [`docs/manuales/`](docs/manuales/) |
| 🧪 **Pruebas por componente** con su guía | [`pruebas/`](pruebas/) |
| 🎨 Diseño (wireframes) y presentación de componentes | [`docs/Tlaloc.pdf`](docs/Tlaloc.pdf) · [`docs/Tlaloc-Presentation.pdf`](docs/Tlaloc-Presentation.pdf) |


## Cómo funciona

```
 ESP32 (sensores + bombas + reglas de seguridad)
    │  MQTT   tlaloc/t3/level → 75        tlaloc/p1/cmd ← start
    ▼
 servidor/  broker MQTT + Flask + reglas + Lalo + bot de Telegram ──► MySQL (base "tlaloc")
    │  REST  /api/...
    ▼
 web/  http://localhost:5050   (y desde el celular con la IP de la computadora)
```

**Tanques**
| Tanque | Qué guarda |
|---|---|
| T1 · Service water | agua de la red (con válvula flotador) |
| T2 · Rain collection | lluvia que cae del techo |
| T3 · Filtered rain | lluvia después del filtro |

**Bombas** (sumergibles de 3–5 V, cada una con un transistor TIP120)
- **P1**: T2 → filtro → T3
- **P2**: T3 → salida de la casa (lluvia filtrada)
- **P3**: T1 → salida de la casa (servicio)

**Sensores**: 3× HC-SR04 (nivel), 2× PH-4502C (pH en T3 y T1), turbidez simulada con 2 potenciómetros (0–20 NTU), 2× YF-S401 (flujo de salida de cada tanque).

**Llave de la casa**: un interruptor en el ESP32 abre o cierra el agua, y el ESP32 elige la fuente según el modo. Unos LEDs representan las salidas de la casa: verdes = sale lluvia filtrada, azules = sale agua de servicio.

### Reglas
- **Seguridad (en el ESP32, funcionan aunque se caiga el WiFi):** una bomba se para si su tanque baja de 20 % (no trabaja en seco); P1 se para cuando T3 llega a 90 %; P2 y P3 nunca juntas; máximo 3 min por corrida; si se pierde el servidor más de 10 s se paran las bombas que prendió la app.
- **Modos:** *Automatic* (el sistema decide), *Assisted* (Lalo pide permiso en la app o en Telegram), *Manual* (el usuario elige).
- **Calidad:** cada lote en T3 se evalúa con todas las bombas apagadas: pH 6.5–8.5 y turbidez ≤ 5 NTU. Mientras no cumpla, P2 queda bloqueada.

## La página web

| Water | Usage | Control |
|---|---|---|
| ![Water](docs/img/water.png) | ![Usage](docs/img/usage.png) | ![Control](docs/img/control.png) |

| Lalo (asistente) | Celular |
|---|---|
| ![Lalo](docs/img/lalo.png) | ![Mobile](docs/img/mobile.png) |

Cinco pantallas (Home, Water, Usage, Control, Lalo) + alertas + ajustes. Lalo responde con los datos reales del sistema (respuestas armadas, sin IA externa). Si abres `web/index.html` con doble clic, entra en **modo demo** con datos de ejemplo.

## Carpetas

| Carpeta | Qué hay |
|---|---|
| `firmware/tlaloc/` | Programa final del ESP32 |
| `pruebas/01…08/` | Una prueba por componente, cada una con su `conexiones.html` (diagrama, pasos, qué debes ver, qué hacer si falla) |
| `servidor/` | `servidor.py` (broker MQTT + Flask), `nucleo.py` (reglas, evaluación, alertas), `lalo.py`, `telegram_bot.py`, `db.py`, `schema.sql`, `config.py`, simulador del ESP32 |
| `web/` | La página (HTML, CSS y JS sin frameworks, gráficas SVG propias) |
| `conexiones/` | `conexiones_tlaloc.html`: diagrama completo, tabla de pines y alimentación. `_generar.py` lo vuelve a crear junto con las guías de `pruebas/` |
| `docs/` | Booklet, diapositivas, diseño (`Tlaloc.pdf`, `tlaloc-wireframes-v3.html`), capturas, `circuito/` y `manuales/` |

## Cómo correrlo

**Requisitos:** Python 3.10+, MySQL 8 (opcional: sin MySQL usa un archivo SQLite de prueba), Arduino IDE con el core ESP32 y la librería **PubSubClient**.

1. **Base de datos (una vez):** abre `servidor/schema.sql` en MySQL Workbench como root y ejecútalo. Crea la base `tlaloc` y el usuario `tlaloc`. En Windows también sirve `servidor/preparar_mysql.bat`.
2. **Servidor:** doble clic en `servidor/iniciar.command` (Mac) o `servidor/iniciar.bat` (Windows). La primera vez instala lo necesario. Abre `http://localhost:5050`; la ventana muestra la IP que va en el ESP32.
3. **Probar sin hardware (opcional):** `servidor/simular.command` / `simular.bat` hace de ESP32 por MQTT. Para tener historial: `python servidor/sembrar_historial.py` (14 días **simulados**).
4. **Hardware:** sigue `conexiones/conexiones_tlaloc.html` y las pruebas `pruebas/01 → 08`. Cada una dice qué número anotar para calibrar.
5. **Firmware:** en `firmware/tlaloc/` copia `credenciales.ejemplo.h` como **`credenciales.h`** y pon tus redes WiFi y la IP del servidor (lo mismo en `pruebas/06_wifi_mqtt/`). Ajusta las calibraciones al inicio de `tlaloc.ino`, súbelo con placa *ESP32 Dev Module* y apaga el simulador.

> `credenciales.h` está en `.gitignore`: las claves WiFi nunca se suben al repositorio.

**Red:** el ESP32 y la computadora deben estar en la misma red de 2.4 GHz. En la escuela usamos el hotspot del celular (iPhone: activar "Maximizar compatibilidad").

### Telegram (opcional)
1. Crea un bot con **@BotFather** y pega el token en `servidor/config.py` (`TELEGRAM_TOKEN`).
2. En la página: Settings → Notifications → **Link Telegram** y manda `/link 123456` al bot.
3. Comandos: `/status /tanks /quality /alerts /report`. Las solicitudes del modo Assisted llegan con botones.

## Pines del ESP32

| Función | GPIO |
|---|---|
| Nivel T1 / T2 / T3 (trig, echo) | 17,16 / 23,22 / 19,18 |
| pH T3 / pH T1 | 34 / 35 |
| Turbidez simulada T3 / T1 (potenciómetros) | 36 / 39 |
| Flujo F1 (salida T3) / F2 (salida T1) | 21 / 4 |
| Bombas P1 / P2 / P3 (base del TIP120) | 25 / 26 / 27 |
| Llave (interruptor a GND) | 33 |
| LEDs de las salidas (base del NPN) | 13 |

## Equipo

Abril Odette Jiménez Sánchez · Arturo Sebastián García Soto · Georgina García Martínez · Eithan Marc Banhaim

Implementation of Internet of Things · Grupo 502 · Prof. Pedro Nájera García
Tecnológico de Monterrey, Campus Querétaro · diciembre 2026.

## Videos

- 🎥 **Presentación final · sesión completa de 15 min** (presentación, demostración y preguntas de los jueces): [Evidencia Oral "Tlaloc" · Google Drive](https://drive.google.com/file/d/17_y2r6lqswphDLMfWSgoldzznCWbsvks/view?usp=sharing)
- **Participación de cada integrante:** en la misma grabación; al inicio se identifican el proyecto y los cuatro integrantes, y cada uno presenta su parte.

## Referencias

- Espressif Systems. *ESP32 Series Datasheet* y *ESP32 Technical Reference Manual*. https://www.espressif.com/en/support/documents/technical-documents (copias en `docs/manuales/`)
- ElecFreaks. *Ultrasonic Ranging Module HC-SR04*. https://cdn.sparkfun.com/datasheets/Sensors/Proximity/HCSR04.pdf
- onsemi. *TIP120/TIP121/TIP122 Darlington transistors*. https://www.onsemi.com/download/data-sheet/pdf/tip120-d.pdf
- DFRobot. *Turbidity sensor SEN0189* (sensor real para la siguiente versión). https://wiki.dfrobot.com/Turbidity_sensor_SKU__SEN0189
- OASIS. *MQTT Version 3.1.1*. https://docs.oasis-open.org/mqtt/mqtt/v3.1.1/mqtt-v3.1.1.html
- PubSubClient (cliente MQTT para Arduino). https://github.com/knolleary/pubsubclient
- Flask. https://flask.palletsprojects.com · amqtt (broker MQTT en Python). https://github.com/Yakifo/amqtt
- INEGI, Sistema de Información de Derechos Sociales (2024), vía Xataka México: solo 53.4 % de la población recibe agua diario. https://www.xataka.com.mx/otros-1/agua-derecho-mexico-solo-mitad-poblacion-recibe-todos-dias-casa
- SEDEMA CDMX. Evaluaciones internas del programa *Cosecha de Lluvia* 2022 y 2023. https://www.sedema.cdmx.gob.mx/storage/app/media/CosechaDeLluvia/Evaluacion_interna_del_programa_social_Cosecha_de_Lluvia_2022.pdf
