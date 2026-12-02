/*
  Prueba 05 · 3 bombas con transistores TIP120 (P1, P2, P3)   [antes era con módulo de relés]
  Monitor Serie a 115200 con "Nueva línea" (Newline).

  Circuito de cada bomba (igual para las 3):
    GPIO ── resistencia 1 kΩ ── Base del TIP120
    Emisor del TIP120 ── GND (común con el GND del ESP32)
    Colector del TIP120 ── cable NEGRO (−) de la bomba
    Cable ROJO (+) de la bomba ── 5 V de la fuente
    Diodo 1N4007 en paralelo con la bomba: franja (cátodo) hacia +5 V

  PASO A · bombas FUERA del agua solo 1 s (escúchalas), o mejor con un LED + 220 Ω en lugar de la bomba.
  PASO B · bombas DENTRO del agua (nunca en seco): verifica que cada una suba el agua por encima del
           borde por su ruta (P1 T2→filtro→T3, P2 T3→llave del jardín, P3 T1→llave del jardín).
  Mide el tiempo para llenar 0.5 L y anota el caudal real (servidor/config.py → CAUDAL_BOMBA_LMIN).

  1/2/3 = prender/apagar P1/P2/P3 · 0 = todo apagado · c = ciclo 2 s cada una
  Por seguridad cada bomba se apaga sola después de 10 s en esta prueba.
*/
const bool SALIDA_ACTIVA_ALTA = true;    // con TIP120: HIGH = bomba prendida
const int PIN[3] = {25, 26, 27};
const char* NOMBRE[3] = {"P1 · Filter (T2→T3)", "P2 · Rain (T3→llave)", "P3 · Service (T1→llave)"};
bool on[3] = {false, false, false};
unsigned long desde[3] = {0, 0, 0};

void poner(int i, bool v) {
  on[i] = v; desde[i] = millis();
  digitalWrite(PIN[i], (v == SALIDA_ACTIVA_ALTA) ? HIGH : LOW);
  Serial.printf("%s -> %s\n", NOMBRE[i], v ? "ENCENDIDA" : "apagada");
}

void setup() {
  for (int i = 0; i < 3; i++) { pinMode(PIN[i], OUTPUT); digitalWrite(PIN[i], SALIDA_ACTIVA_ALTA ? LOW : HIGH); }
  Serial.begin(115200);
  delay(500);
  Serial.println("\n=== Prueba 05 · Bombas con TIP120 ===");
  Serial.println("1/2/3 = prender/apagar P1/P2/P3 · 0 = todo apagado · c = ciclo 2 s cada una");
  Serial.println("Si alguna bomba se prende sola al arrancar: revisa la resistencia de base y el GND común.");
}

void loop() {
  for (int i = 0; i < 3; i++) if (on[i] && millis() - desde[i] > 10000) { Serial.print("(10 s) "); poner(i, false); }
  if (!Serial.available()) return;
  char c = Serial.read();
  if (c >= '1' && c <= '3') {
    int i = c - '1';
    if (!on[i] && ((i == 1 && on[2]) || (i == 2 && on[1]))) { Serial.println("P2 y P3 nunca juntas: apaga la otra primero"); return; }
    poner(i, !on[i]);
  }
  if (c == '0') for (int i = 0; i < 3; i++) if (on[i]) poner(i, false);
  if (c == 'c') for (int i = 0; i < 3; i++) { poner(i, true); delay(2000); poner(i, false); delay(500); }
}
