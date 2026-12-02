/*
  TLALOC · programa principal del ESP32
  --------------------------------------
  - Lee 3 niveles (HC-SR04), 2 pH (PH-4502C), turbidez SIMULADA en T3 y T1
    (2 potenciómetros, 0–20 NTU) y 2 flujos (YF-S401: F1 en la caída de T3, F2 en la caída de T1).
  - Maneja las 3 bombas con 3 transistores TIP120: P1 (T2 → filtro → T3), P2 (T3 → llave), P3 (T1 → llave).
  - LLAVE del jardín = interruptor de enclavamiento en GPIO33 (a GND): cada clic abre/cierra (máx. 3 min).
    El ESP32 decide de qué tanque sale el agua según el modo, aunque el servidor esté apagado:
      · Automatic: P2 si T3 ≥ 20 % y el lote cumple; si no, P3 (respeta la prioridad de Settings)
      · Assisted : usa la fuente que el usuario aceptó en la app (vale 10 min)
      · Manual   : usa la fuente elegida en la app (Filtered rain / Service)
    El botón de la app ("Open tap") hace lo mismo que tocar la llave.
  - LEDs de las llaves representativas (GPIO13): verde = la ruta actual es lluvia filtrada (P2).
  - Reglas de seguridad AQUÍ, junto a las bombas (funcionan aunque se caiga el WiFi):
      · una bomba se para si su tanque baja del mínimo (20 %) → no trabaja en seco
      · P1 se para cuando T3 llega al máximo (90 %) → no se derrama
      · P2 y P3 nunca juntas
      · máximo 3 minutos por corrida
      · si se pierde el servidor más de 10 s, se paran las bombas que prendió la app
        (las que abrió la llave siguen, porque alguien está ahí y puede cerrarla; igual tienen el máximo de 3 min)
  - Publica por MQTT cada 3 s y recibe comandos. Monitor Serie (115200), comandos para probar sin WiFi:
      p1 start | p1 stop | ... | stop | tap | toque | modo automatic|assisted|manual | fuente p2|p3

  Conexiones: conexiones/conexiones_tlaloc.html
  Placa: "ESP32 Dev Module". Librería: PubSubClient (Nick O'Leary) desde el Library Manager.
*/
#include <WiFi.h>
#include <PubSubClient.h>
#include <Preferences.h>
#include <ESPmDNS.h>

// ======================= 1. LO QUE TIENES QUE CAMBIAR =======================
// Dos redes: el ESP32 prueba una y, si no conecta en 20 s, la otra (y así hasta conectar).
// Cada red trae la computadora que hace de servidor en ella:
//   servidor = la IP que imprime el servidor al arrancar ("En el ESP32 pon: MQTT_SERVIDOR = ...") → cópiala aquí
//   pc       = respaldo: si esa IP no responde 2 veces, el ESP32 busca la computadora por su nombre (pc.local),
//              así funciona aunque el hotspot le cambie la IP. "" = no buscar.
// Redes WiFi (nombre, clave, IP del servidor…) en credenciales.h — ese archivo NO se sube a GitHub.
// Primera vez: copia credenciales.ejemplo.h como credenciales.h y pon tus redes.
#include "credenciales.h"
const int NUM_REDES = sizeof(REDES) / sizeof(REDES[0]);
const int   MQTT_PUERTO    = 1883;

// Qué está conectado. Pon false en lo que aún no instalas (un pin analógico al aire da números al azar).
const bool USAR_NIVEL[3]        = {true, true, true};   // T1, T2, T3
const bool USAR_PH_T1           = true;    // calibrado 25-nov (prueba 02)
const bool USAR_PH_T3           = true;    // calibrado 25-nov (prueba 02)
const bool USAR_TURBIDEZ_T3_SIM = true;    // potenciómetro en T3 (GPIO36) · prueba 03b
const bool USAR_TURBIDEZ_T1_SIM = true;  // potenciómetro en T1 (GPIO39) · prueba 03b
const bool USAR_FLUJO_F1        = true;    // activado 29-nov (factor 98 sin calibrar, falta prueba 04 con 1 L)
const bool USAR_FLUJO_F2        = true;    // activado 29-nov (factor 98 sin calibrar, falta prueba 04 con 1 L)
const bool USAR_TOQUE           = true;    // llave = BOTÓN en GPIO32 a GND (29-nov, antes aluminio táctil)
const bool USAR_LEDS            = false;   // LEDs de las llaves · prueba 08

// ======================= 2. CALIBRACIÓN (sale de pruebas/) ==================
// Nivel: distancia del sensor al agua con el tanque VACÍO y LLENO (prueba 01).
// Tanques reales (24-nov): Ø 13 cm, sensor → fondo = 22 cm, se llena hasta 17 cm de agua
// → lleno = 22 − 17 = 5 cm del sensor (5 cm de margen). 100 % = 17 cm de agua ≈ 2.26 L.
const float DIST_VACIO_CM[3] = {22.0, 22.0, 22.0};   // T1, T2, T3
const float DIST_LLENO_CM[3] = { 5.0,  5.0,  5.0};
// pH: voltaje del sensor en buffer pH 7 y pH 4 (prueba 02)
// 25-nov: V7 medido en solución pH 7; V4 = V7 + 0.90 → pendiente ~0.30 V/pH estimada con agua de jamaica
const float PH_T1_V7 = 1.820, PH_T1_V4 = 2.720;
const float PH_T3_V7 = 1.826, PH_T3_V4 = 2.726;
// Turbidez simulada T3 y T1: potenciómetro 0–3.3 V → 0–20 NTU (lineal, sin divisor)
const float NTU_POT_MAX = 20.0;
// Flujo YF-S401: frecuencia (Hz) = 98 × caudal (L/min)  → 5880 pulsos por litro (prueba 04)
const float FLUJO_FACTOR = 98.0;
// Bombas con TIP120 (prueba 05): HIGH en la base = bomba prendida.
const bool SALIDA_ACTIVA_ALTA = true;
// Llave = interruptor de enclavamiento 8.5 mm (6 pines, se queda hundido): GPIO33 → centro/orilla → GND,
// con INPUT_PULLUP. Cada CAMBIO estable (hundir o soltar, ≥ BOTON_MS) = una acción de la llave.
const unsigned long BOTON_MS = 50;

// ======================= 3. PINES ===========================================
const int TRIG[3] = {17, 23, 19};      // T1, T2, T3
const int ECHO[3] = {16, 22, 18};
const int PIN_PH_T3 = 34;
const int PIN_PH_T1 = 35;
const int PIN_TURBIDEZ_T3_SIM = 36;    // VP · potenciómetro a 3.3 V, sin divisor
const int PIN_TURBIDEZ_T1_SIM = 39;    // VN · potenciómetro a 3.3 V, sin divisor
const int PIN_FLUJO_F1 = 21;           // caída de T3 (después de P2)
const int PIN_FLUJO_F2 = 4;            // caída de T1 (después de P3)
const int PIN_BOMBA[3] = {25, 26, 27}; // P1, P2, P3 → base de cada TIP120 (1 kΩ + 10 kΩ a GND)
const int PIN_TOQUE = 33;              // interruptor de la llave (la otra pata a GND) · cableado real en 33 (29-nov)
const int PIN_LEDS = 13;               // base del NPN de los LEDs verdes (1 kΩ)
const float DIVISOR = 1.5;             // divisor 10k/20k: voltaje real = voltaje en el pin × 1.5

// ======================= Reglas =============================================
float nivelMin = 20, nivelMax = 90;    // el servidor puede cambiarlos (tlaloc/limits)
const unsigned long MAX_CORRIDA_MS = 180000;
const unsigned long SIN_SERVIDOR_MS = 10000;
const unsigned long PUBLICAR_MS = 3000;
const unsigned long ASISTIDA_MS = 600000;   // la fuente aceptada en Assisted vale 10 min

const char* NOMBRE_T[3] = {"t1", "t2", "t3"};
const char* NOMBRE_P[3] = {"p1", "p2", "p3"};
const int ORIGEN[3] = {1, 2, 0};       // de qué tanque saca agua cada bomba: P1←T2, P2←T3, P3←T1

WiFiClient red;
PubSubClient mqtt(red);
Preferences memoria;

float nivelPct[3] = {NAN, NAN, NAN}, distCm[3] = {NAN, NAN, NAN};
float phT1 = NAN, phT3 = NAN, ntuT3 = NAN, ntuT1 = NAN;
float caudal[2] = {0, 0};
bool bomba[3] = {false, false, false};
bool porLlave[3] = {false, false, false};   // la prendió la llave (toque o botón de la app)
unsigned long inicioBomba[3] = {0, 0, 0};
unsigned long msConectado = 0;

// Lo que el ESP32 necesita saber para decidir la fuente de la llave (se guarda en memoria por si no hay servidor)
String modo = "assisted";        // automatic | assisted | manual        (tlaloc/mode)
String fuenteManual = "p3";      // p2 | p3                              (tlaloc/tap/manual)
String evalT3 = "nodata";        // meets | pending | treatment | out | nodata   (tlaloc/t3/eval)
String prioridad = "t3";         // t3 | t1                              (tlaloc/priority)
String asistida = "none";        // p2 | p3 | none                       (tlaloc/tap/assist)
unsigned long asistidaDesde = 0;
String rutaPublicada = "";

volatile unsigned long pulsos[2] = {0, 0};
void IRAM_ATTR pulsoF1() { pulsos[0]++; }
void IRAM_ATTR pulsoF2() { pulsos[1]++; }
unsigned long pulsosPrev[2] = {0, 0}, msPrevFlujo = 0;

void accionLlave(const char* quien);

// ======================= Llave táctil =======================================
bool botonEstable = false;                       // último estado aceptado (true = cerrado a GND)
bool botonCrudo = false;
unsigned long botonDesde = 0;

void revisarToque() {
  if (!USAR_TOQUE) return;
  static unsigned long ultima = 0;
  if (millis() - ultima < 5) return;
  ultima = millis();
  bool cerrado = digitalRead(PIN_TOQUE) == LOW;
  if (cerrado != botonCrudo) { botonCrudo = cerrado; botonDesde = millis(); return; }   // empezó un cambio
  if (cerrado != botonEstable && millis() - botonDesde >= BOTON_MS) {                    // cambio estable
    botonEstable = cerrado;
    Serial.printf("  Botón: %s\n", cerrado ? "hundido" : "suelto");
    accionLlave("button");
  }
}

// delay() que sigue revisando la llave, para no perder toques mientras se mide
void esperar(unsigned long ms) {
  unsigned long t = millis();
  while (millis() - t < ms) { revisarToque(); delay(1); }
}

// ======================= Sensores ===========================================
float medirDistanciaUna(int trig, int echo) {
  digitalWrite(trig, LOW);  delayMicroseconds(2);
  digitalWrite(trig, HIGH); delayMicroseconds(10);
  digitalWrite(trig, LOW);
  unsigned long us = pulseIn(echo, HIGH, 30000);
  if (us == 0) return NAN;
  return us * 0.0343 / 2.0;
}

float medirDistancia(int trig, int echo) {      // mediana de 5: quita brincos
  float v[5]; int n = 0;
  for (int i = 0; i < 5; i++) {
    float d = medirDistanciaUna(trig, echo);
    if (!isnan(d) && d > 2 && d < 400) v[n++] = d;
    esperar(25);
  }
  if (n == 0) return NAN;
  for (int i = 0; i < n; i++) for (int j = i + 1; j < n; j++) if (v[j] < v[i]) { float t = v[i]; v[i] = v[j]; v[j] = t; }
  return v[n / 2];
}

// Una lectura fallida suelta (p. ej. al arrancar la bomba que está en ese tanque) no cuenta:
// se conserva el último nivel bueno hasta FALLOS_NIVEL_MAX fallas seguidas (~1.5 s con bomba prendida).
// Después de eso el nivel queda en "sin lectura" y la regla de seguridad apaga la bomba como siempre.
const int FALLOS_NIVEL_MAX = 3;
int fallosNivel[3] = {0, 0, 0};

void medirNiveles() {
  for (int t = 0; t < 3; t++) {
    if (!USAR_NIVEL[t]) continue;
    float d = medirDistancia(TRIG[t], ECHO[t]);
    if (isnan(d)) {
      if (++fallosNivel[t] >= FALLOS_NIVEL_MAX) { distCm[t] = NAN; nivelPct[t] = NAN; }
      else Serial.printf("  Nivel %s: lectura fallida %d/%d (se usa la última buena)\n", NOMBRE_T[t], fallosNivel[t], FALLOS_NIVEL_MAX);
      continue;
    }
    fallosNivel[t] = 0;
    distCm[t] = d;
    float p = (DIST_VACIO_CM[t] - d) / (DIST_VACIO_CM[t] - DIST_LLENO_CM[t]) * 100.0;
    nivelPct[t] = constrain(p, 0, 100);
  }
}

float leerVoltajePin(int pin) {                 // voltaje en el pin (promedio de 30)
  uint32_t suma = 0;
  for (int i = 0; i < 30; i++) { suma += analogReadMilliVolts(pin); esperar(2); }
  return (suma / 30.0) / 1000.0;
}
float leerVoltaje(int pin) { return leerVoltajePin(pin) * DIVISOR; }   // sensores de 5 V con divisor

float calcularPH(float v, float v7, float v4) {
  float voltsPorPH = (v4 - v7) / 3.0;
  if (fabs(voltsPorPH) < 0.01) return NAN;
  float ph = 7.0 - (v - v7) / voltsPorPH;
  return (ph < 0 || ph > 14) ? NAN : ph;
}

float ntuPot(int pin) {                         // potenciómetro: 0 V = 0 NTU, 3.3 V = NTU_POT_MAX
  return constrain(leerVoltajePin(pin) / 3.3 * NTU_POT_MAX, 0, NTU_POT_MAX);
}

void medirCalidad() {
  if (USAR_PH_T1) phT1 = calcularPH(leerVoltaje(PIN_PH_T1), PH_T1_V7, PH_T1_V4);
  if (USAR_PH_T3) phT3 = calcularPH(leerVoltaje(PIN_PH_T3), PH_T3_V7, PH_T3_V4);
  if (USAR_TURBIDEZ_T3_SIM) ntuT3 = ntuPot(PIN_TURBIDEZ_T3_SIM);
  if (USAR_TURBIDEZ_T1_SIM) ntuT1 = ntuPot(PIN_TURBIDEZ_T1_SIM);
}

void medirFlujo() {
  noInterrupts();
  unsigned long p[2] = {pulsos[0], pulsos[1]};
  interrupts();
  float seg = (millis() - msPrevFlujo) / 1000.0;
  msPrevFlujo = millis();
  for (int i = 0; i < 2; i++) {
    unsigned long nuevos = p[i] - pulsosPrev[i];
    pulsosPrev[i] = p[i];
    caudal[i] = seg > 0 ? (nuevos / seg) / FLUJO_FACTOR : 0;
  }
}
float litrosTotales(int i) { return pulsos[i] / (FLUJO_FACTOR * 60.0); }

// ======================= Bombas =============================================
void publicar(const char* topic, const String& msg, bool retener = false) {
  if (mqtt.connected()) mqtt.publish(topic, msg.c_str(), retener);
}

void evento(int b, const char* que, const char* motivo) {
  String m = String(NOMBRE_P[b]) + " " + que + " " + motivo;
  Serial.println("  >> " + m);
  publicar("tlaloc/event", m);
}

void escribirSalida(int b, bool on) {
  digitalWrite(PIN_BOMBA[b], (on == SALIDA_ACTIVA_ALTA) ? HIGH : LOW);
}

void ponerBomba(int b, bool on, const char* motivo) {
  if (bomba[b] == on) return;
  bomba[b] = on;
  escribirSalida(b, on);
  if (on) inicioBomba[b] = millis();
  else {
    porLlave[b] = false;
    if (motivo) evento(b, "stop", motivo);
  }
  Serial.printf("  %s -> %s\n", NOMBRE_P[b], on ? "ENCENDIDA" : "apagada");
  publicar((String("tlaloc/") + NOMBRE_P[b] + "/state").c_str(), on ? "running" : "off", true);
}

// Devuelve el motivo por el que NO puede arrancar (o nullptr si sí puede)
const char* bloqueo(int b) {
  float origen = nivelPct[ORIGEN[b]];
  if (isnan(origen)) return "no_level";
  if (origen < nivelMin) return "dry_run";
  if (b == 0) {
    if (isnan(nivelPct[2])) return "no_level";
    if (nivelPct[2] >= nivelMax) return "full";
  }
  if (b == 1 && bomba[2]) return "interlock";
  if (b == 2 && bomba[1]) return "interlock";
  return nullptr;
}

void pedirArranque(int b) {                    // comando de la app (tlaloc/pX/cmd start)
  const char* r = bloqueo(b);
  if (r) { evento(b, "refused", r); return; }
  ponerBomba(b, true, nullptr);
}

void pararTodo(const char* motivo) {
  for (int b = 0; b < 3; b++) ponerBomba(b, false, bomba[b] ? motivo : nullptr);
}

// ======================= Llave: de qué tanque sale el agua ==================
// Para la llave, P2 además necesita que el último lote de T3 cumpla los criterios.
const char* bloqueoLlave(int b) {
  const char* r = bloqueo(b);
  if (r) return r;
  if (b == 1 && evalT3 != "meets") return "not_approved";
  return nullptr;
}

bool asistidaVigente() {
  return asistida != "none" && millis() - asistidaDesde < ASISTIDA_MS;
}

// Devuelve 1 (P2), 2 (P3) o -1 si no hay fuente; en motivo deja por qué.
int elegirFuente(const char** motivo) {
  *motivo = nullptr;
  if (modo == "manual" || modo == "assisted") {
    if (modo == "assisted" && !asistidaVigente()) { *motivo = "not_accepted"; return -1; }
    int b = ((modo == "manual" ? fuenteManual : asistida) == "p2") ? 1 : 2;
    const char* r = bloqueoLlave(b);
    if (r) { *motivo = r; return -1; }
    return b;
  }
  int orden[2] = {1, 2};                        // automatic: P2 primero (o P3 si la prioridad es T1)
  if (prioridad == "t1") { orden[0] = 2; orden[1] = 1; }
  for (int i = 0; i < 2; i++) if (!bloqueoLlave(orden[i])) return orden[i];
  *motivo = "no_source";
  return -1;
}

void avisoLlave(const char* accion, int b, const char* detalle, const char* quien) {
  // formato: "start p2 automatic touch" | "stop p3 tap app" | "refused none not_approved touch"
  String m = String(accion) + " " + (b < 0 ? "none" : NOMBRE_P[b]) + " " + detalle + " " + quien;
  Serial.println("  LLAVE >> " + m);
  publicar("tlaloc/tap/event", m);
}

void accionLlave(const char* quien) {
  for (int b = 1; b <= 2; b++) {                // si sale agua, el toque la cierra
    if (bomba[b]) { avisoLlave("stop", b, "tap", quien); ponerBomba(b, false, "tap"); return; }
  }
  const char* motivo;
  int b = elegirFuente(&motivo);
  if (b < 0) { avisoLlave("refused", -1, motivo, quien); return; }
  avisoLlave("start", b, modo.c_str(), quien);  // primero el aviso: así el servidor sabe que fue la llave
  ponerBomba(b, true, nullptr);
  porLlave[b] = true;
}

String rutaActual() {
  if (bomba[1]) return "p2";
  if (bomba[2]) return "p3";
  const char* m;
  int b = elegirFuente(&m);
  return b == 1 ? "p2" : b == 2 ? "p3" : "none";
}

void actualizarRuta(bool forzar) {
  String r = rutaActual();
  if (USAR_LEDS) digitalWrite(PIN_LEDS, r == "p2" ? HIGH : LOW);   // verde = lluvia filtrada
  if (r != rutaPublicada || forzar) {
    rutaPublicada = r;
    publicar("tlaloc/tap/route", r, true);
  }
}

void reglasSeguridad() {
  for (int b = 0; b < 3; b++) {
    if (!bomba[b]) continue;
    float origen = nivelPct[ORIGEN[b]];
    bool eraLlave = porLlave[b];
    if (isnan(origen)) ponerBomba(b, false, "no_level");
    else if (origen < nivelMin) {
      ponerBomba(b, false, "dry_run");
      // Automatic: si la lluvia se acabó con la llave abierta, sigue con agua de servicio
      if (b == 1 && eraLlave && modo == "automatic" && !bloqueoLlave(2)) {
        avisoLlave("start", 2, "automatic", "fallback");
        ponerBomba(2, true, nullptr);
        porLlave[2] = true;
      }
    }
    else if (b == 0 && !isnan(nivelPct[2]) && nivelPct[2] >= nivelMax) ponerBomba(b, false, "full");
    else if (millis() - inicioBomba[b] > MAX_CORRIDA_MS) ponerBomba(b, false, "max_time");
  }
  if (bomba[1] && bomba[2]) ponerBomba(2, false, "interlock");
}

// ======================= Memoria (lo último que dijo el servidor) ===========
void guardar(const char* clave, const String& valor) { memoria.putString(clave, valor); }
void cargarMemoria() {
  memoria.begin("tlaloc", false);
  modo = memoria.getString("modo", modo);
  fuenteManual = memoria.getString("manual", fuenteManual);
  evalT3 = memoria.getString("eval", evalT3);
  prioridad = memoria.getString("prio", prioridad);
}

// ======================= MQTT ===============================================
void alRecibir(char* topic, byte* datos, unsigned int largo) {
  String t(topic), m;
  for (unsigned int i = 0; i < largo; i++) m += (char)datos[i];
  m.trim();
  Serial.printf("  << %s : %s\n", topic, m.c_str());
  if (t == "tlaloc/all/cmd" && m == "stop") { pararTodo("stop_all"); return; }
  if (t == "tlaloc/limits") {
    int coma = m.indexOf(',');
    if (coma > 0) { nivelMin = m.substring(0, coma).toFloat(); nivelMax = m.substring(coma + 1).toFloat(); }
    return;
  }
  if (t == "tlaloc/mode" && (m == "automatic" || m == "assisted" || m == "manual")) {
    if (m != modo) { modo = m; guardar("modo", m); }
    return;
  }
  if (t == "tlaloc/tap/manual" && (m == "p2" || m == "p3")) {
    if (m != fuenteManual) { fuenteManual = m; guardar("manual", m); }
    return;
  }
  if (t == "tlaloc/tap/assist") {
    asistida = (m == "p2" || m == "p3") ? m : "none";
    asistidaDesde = millis();
    return;
  }
  if (t == "tlaloc/t3/eval") {
    if (m != evalT3) { evalT3 = m; guardar("eval", m); }
    return;
  }
  if (t == "tlaloc/priority" && (m == "t3" || m == "t1")) {
    if (m != prioridad) { prioridad = m; guardar("prio", m); }
    return;
  }
  if (t == "tlaloc/tap/cmd" && m == "toggle") { accionLlave("app"); return; }
  for (int b = 0; b < 3; b++) {
    if (t == String("tlaloc/") + NOMBRE_P[b] + "/cmd") {
      if (m == "start") pedirArranque(b);
      else if (m == "stop") ponerBomba(b, false, "user");
    }
  }
}

unsigned long msIntentoWifi = 0, msIntentoMqtt = 0;
int fallosMqtt = 0;
bool mdnsListo = false;
int redActual = 0;                     // índice en REDES de la red que se está usando / probando
int redServidor = -1;                  // red para la que ya se configuró el servidor MQTT
String servidorActual = REDES[0].servidor;

// Al conectar a una red, apuntar MQTT a la computadora de esa red.
void usarServidorDeRed() {
  if (redServidor == redActual) return;
  redServidor = redActual;
  servidorActual = REDES[redActual].servidor;
  mqtt.setServer(REDES[redActual].servidor, MQTT_PUERTO);
  fallosMqtt = 0;
}

// Busca la computadora del servidor por nombre (mDNS) cuando la IP fija no responde.
void buscarServidorPorNombre() {
  const char* pc = REDES[redActual].pc;
  if (strlen(pc) == 0) return;
  if (!mdnsListo) mdnsListo = MDNS.begin("tlaloc-esp32");
  Serial.printf("MQTT: buscando %s.local ... ", pc);
  IPAddress ip = MDNS.queryHost(pc, 2000);
  if (ip != IPAddress(0, 0, 0, 0)) {
    mqtt.setServer(ip, MQTT_PUERTO);
    servidorActual = ip.toString();
    Serial.printf("encontrada en %s (pon esta IP en REDES)\n", servidorActual.c_str());
  } else {
    Serial.println("no respondió. Revisa que la computadora esté en la misma red.");
  }
}

void revisarConexion() {
  if (WiFi.status() != WL_CONNECTED) {
    if (msIntentoWifi == 0 || millis() - msIntentoWifi > 20000) {
      // estado: 1 = no encuentra la red, 4 = conexión falló (¿contraseña?), 6 = desconectado
      if (msIntentoWifi != 0) {
        Serial.printf("WiFi: \"%s\" no conectó (estado %d). Pruebo la otra red...\n", REDES[redActual].nombre, WiFi.status());
        WiFi.disconnect();
        redActual = (redActual + 1) % NUM_REDES;
      }
      Serial.printf("WiFi: conectando a \"%s\"...\n", REDES[redActual].nombre);
      msIntentoWifi = millis();
      WiFi.begin(REDES[redActual].nombre, REDES[redActual].clave);
    }
    return;
  }
  msIntentoWifi = 0;                   // conectado: si se cae, reintenta primero esta misma red
  usarServidorDeRed();
  if (mqtt.connected()) { msConectado = millis(); mqtt.loop(); return; }
  if (millis() - msIntentoMqtt < 3000) return;
  if (fallosMqtt >= 2) { buscarServidorPorNombre(); fallosMqtt = 0; }
  msIntentoMqtt = millis();
  Serial.printf("MQTT: conectando a %s:%d ... ", servidorActual.c_str(), MQTT_PUERTO);
  if (mqtt.connect("tlaloc-esp32", "tlaloc/esp32/status", 1, true, "offline")) {
    Serial.println("OK");
    fallosMqtt = 0;
    mqtt.publish("tlaloc/esp32/status", "online", true);
    const char* subs[] = {"tlaloc/p1/cmd", "tlaloc/p2/cmd", "tlaloc/p3/cmd", "tlaloc/all/cmd", "tlaloc/limits",
                          "tlaloc/mode", "tlaloc/tap/manual", "tlaloc/tap/assist", "tlaloc/t3/eval",
                          "tlaloc/priority", "tlaloc/tap/cmd"};
    for (const char* s : subs) mqtt.subscribe(s);
    for (int b = 0; b < 3; b++) publicar((String("tlaloc/") + NOMBRE_P[b] + "/state").c_str(), bomba[b] ? "running" : "off", true);
    actualizarRuta(true);
    msConectado = millis();
  } else {
    fallosMqtt++;
    Serial.printf("falló (estado %d). ¿Servidor prendido? ¿IP correcta? ¿Misma red?\n", mqtt.state());
  }
}

// ======================= Monitor Serie (para probar sin WiFi) ==============
void leerSerie() {
  if (!Serial.available()) return;
  String l = Serial.readStringUntil('\n');
  l.trim(); l.toLowerCase();
  if (l == "stop") { pararTodo("user"); return; }
  if (l == "tap") { accionLlave("serial"); return; }
  if (l == "escanear") {                       // diagnóstico: ¿a qué pin libre llega el cable del botón?
    const int libres[] = {32, 33, 14, 15, 5, 2, 12, 0};
    Serial.print("  ESCANEO");
    for (int p : libres) { pinMode(p, INPUT_PULLUP); delayMicroseconds(50); Serial.printf(" %d=%d", p, digitalRead(p)); }
    Serial.println();
    return;
  }
  if (l == "toque" || l == "boton") { Serial.printf("  boton GPIO%d: %s\n", PIN_TOQUE, digitalRead(PIN_TOQUE) == LOW ? "PRESIONADO" : "suelto"); return; }
  if (l.startsWith("modo ")) { String m = l.substring(5); if (m == "automatic" || m == "assisted" || m == "manual") { modo = m; guardar("modo", m); } return; }
  if (l.startsWith("fuente ")) { String m = l.substring(7); if (m == "p2" || m == "p3") { fuenteManual = m; guardar("manual", m); } return; }
  for (int b = 0; b < 3; b++) {
    if (l == String(NOMBRE_P[b]) + " start") pedirArranque(b);
    if (l == String(NOMBRE_P[b]) + " stop") ponerBomba(b, false, "user");
  }
}

String num(float v, int dec) { return isnan(v) ? String("nan") : String(v, dec); }

void publicarTodo() {
  for (int t = 0; t < 3; t++) {
    if (!USAR_NIVEL[t] || isnan(nivelPct[t])) continue;
    publicar((String("tlaloc/") + NOMBRE_T[t] + "/level").c_str(), String(nivelPct[t], 1));
    publicar((String("tlaloc/") + NOMBRE_T[t] + "/dist").c_str(), String(distCm[t], 1));
  }
  if (USAR_PH_T1 && !isnan(phT1)) publicar("tlaloc/t1/ph", String(phT1, 2));
  if (USAR_PH_T3 && !isnan(phT3)) publicar("tlaloc/t3/ph", String(phT3, 2));
  if (USAR_TURBIDEZ_T3_SIM && !isnan(ntuT3)) publicar("tlaloc/t3/ntu", String(ntuT3, 1));
  if (USAR_TURBIDEZ_T1_SIM && !isnan(ntuT1)) publicar("tlaloc/t1/ntu", String(ntuT1, 1));
  if (USAR_FLUJO_F1) { publicar("tlaloc/f1/flow", String(caudal[0], 2)); publicar("tlaloc/f1/total", String(litrosTotales(0), 3)); }
  if (USAR_FLUJO_F2) { publicar("tlaloc/f2/flow", String(caudal[1], 2)); publicar("tlaloc/f2/total", String(litrosTotales(1), 3)); }
  for (int b = 0; b < 3; b++) publicar((String("tlaloc/") + NOMBRE_P[b] + "/state").c_str(), bomba[b] ? "running" : "off", true);
  actualizarRuta(true);
}

void imprimirTodo() {
  Serial.printf("\n--- %lu s · WiFi %s · MQTT %s · límites %.0f–%.0f %% ---\n", millis() / 1000,
                WiFi.status() == WL_CONNECTED ? WiFi.localIP().toString().c_str() : "no",
                mqtt.connected() ? "OK" : "no", nivelMin, nivelMax);
  for (int t = 0; t < 3; t++)
    if (USAR_NIVEL[t]) Serial.printf("  Nivel %s   %s cm  →  %s %%\n", NOMBRE_T[t], num(distCm[t], 1).c_str(), num(nivelPct[t], 1).c_str());
  Serial.printf("  pH T1 %s · pH T3 %s · turbidez (simulada) T3 %s NTU · T1 %s NTU\n",
                num(phT1, 2).c_str(), num(phT3, 2).c_str(), num(ntuT3, 1).c_str(), num(ntuT1, 1).c_str());
  Serial.printf("  F1 (T3) %.2f L/min (total %.2f L) · F2 (T1) %.2f L/min (total %.2f L)\n", caudal[0], litrosTotales(0), caudal[1], litrosTotales(1));
  Serial.printf("  Bombas: P1 %s · P2 %s · P3 %s\n", bomba[0] ? "ON" : "off", bomba[1] ? "ON" : "off", bomba[2] ? "ON" : "off");
  Serial.printf("  Llave: modo %s · manual %s · aceptada %s · lote T3 %s · ruta %s\n", modo.c_str(), fuenteManual.c_str(),
                asistidaVigente() ? asistida.c_str() : "none", evalT3.c_str(), rutaActual().c_str());
}

// ======================= setup / loop =======================================
void setup() {
  for (int b = 0; b < 3; b++) { pinMode(PIN_BOMBA[b], OUTPUT); escribirSalida(b, false); }   // bombas apagadas primero
  pinMode(PIN_LEDS, OUTPUT); digitalWrite(PIN_LEDS, LOW);
  Serial.begin(115200);
  Serial.setTimeout(20);
  delay(400);
  Serial.println("\n=== TLALOC · ESP32 ===");
  cargarMemoria();
  for (int t = 0; t < 3; t++) { pinMode(TRIG[t], OUTPUT); digitalWrite(TRIG[t], LOW); pinMode(ECHO[t], INPUT); }
  analogReadResolution(12);
  pinMode(PIN_FLUJO_F1, INPUT); pinMode(PIN_FLUJO_F2, INPUT);
  if (USAR_FLUJO_F1) attachInterrupt(digitalPinToInterrupt(PIN_FLUJO_F1), pulsoF1, FALLING);
  if (USAR_FLUJO_F2) attachInterrupt(digitalPinToInterrupt(PIN_FLUJO_F2), pulsoF2, FALLING);
  msPrevFlujo = millis();
  if (USAR_TOQUE) {
    pinMode(PIN_TOQUE, INPUT_PULLUP); delay(5);
    botonEstable = botonCrudo = digitalRead(PIN_TOQUE) == LOW;   // el estado al arrancar no cuenta como clic
    Serial.printf("Llave: botón en GPIO%d (ahora %s)\n", PIN_TOQUE, digitalRead(PIN_TOQUE) == LOW ? "PRESIONADO" : "suelto");
  }
  WiFi.mode(WIFI_STA);
  mqtt.setServer(REDES[0].servidor, MQTT_PUERTO);
  mqtt.setCallback(alRecibir);
  mqtt.setKeepAlive(15);
  medirNiveles();
  actualizarRuta(true);
}

unsigned long msNiveles = 0, msPublicar = 0;
void loop() {
  revisarConexion();
  leerSerie();
  revisarToque();
  bool algunaBomba = bomba[0] || bomba[1] || bomba[2];
  // Con una bomba prendida se mide el nivel cada ~0.5 s para cortar a tiempo
  if (millis() - msNiveles > (algunaBomba ? 500UL : PUBLICAR_MS)) {
    msNiveles = millis();
    medirNiveles();
    reglasSeguridad();
    actualizarRuta(false);
  }
  // Si ya estuvo conectado y se perdió el servidor, nadie puede parar desde la app lo que la app prendió.
  // Lo que abrió la llave sigue (se cierra con otro toque o a los 3 min).
  if (algunaBomba && msConectado != 0 && millis() - msConectado > SIN_SERVIDOR_MS) {
    for (int b = 0; b < 3; b++) if (bomba[b] && !porLlave[b]) ponerBomba(b, false, "offline");
  }
  if (millis() - msPublicar >= PUBLICAR_MS) {
    msPublicar = millis();
    medirCalidad();
    medirFlujo();
    reglasSeguridad();
    imprimirTodo();
    publicarTodo();
  }
}
