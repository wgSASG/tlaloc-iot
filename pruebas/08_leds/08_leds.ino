/*
  Prueba 08 · LEDs de las llaves de la casa (un solo pin: GPIO13)
  Monitor Serie a 115200 con "Nueva línea".

  Fregadero, lavabo y ducha: siempre AZUL (solo servicio).
  Inodoro, jardín y lavado: AZUL con ruta de servicio (P3) y VERDE con ruta de lluvia filtrada (P2).
  Un solo GPIO controla el cambio a través del transistor NPN del esquema de LEDs que ya armamos
  (GPIO13 ── 1 kΩ ── base; emisor a GND). Cada LED lleva su resistencia de 220 Ω.
  En esta prueba solo importa: GPIO13 = HIGH → verdes · GPIO13 = LOW → azules.

  Comandos: g = verde (ruta lluvia, P2) · a = azul (ruta servicio, P3) · p = parpadeo cada 1 s · 0 = apagado
*/
const int PIN_LEDS = 13;
bool parpadeo = false, estado = false;
unsigned long ultimo = 0;

void poner(bool verde) {
  estado = verde;
  digitalWrite(PIN_LEDS, verde ? HIGH : LOW);
  Serial.println(verde ? "Ruta LLUVIA FILTRADA (P2): LEDs VERDES" : "Ruta SERVICIO (P3): LEDs AZULES");
}

void setup() {
  pinMode(PIN_LEDS, OUTPUT);
  digitalWrite(PIN_LEDS, LOW);
  Serial.begin(115200);
  delay(500);
  Serial.println("\n=== Prueba 08 · LEDs (GPIO13) ===");
  Serial.println("g = verde · a = azul · p = parpadeo · 0 = apagado");
}

void loop() {
  if (parpadeo && millis() - ultimo > 1000) { ultimo = millis(); poner(!estado); }
  if (!Serial.available()) return;
  char c = Serial.read();
  if (c == 'g') { parpadeo = false; poner(true); }
  if (c == 'a') { parpadeo = false; poner(false); }
  if (c == 'p') { parpadeo = !parpadeo; Serial.println(parpadeo ? "Parpadeo ON" : "Parpadeo OFF"); }
  if (c == '0') { parpadeo = false; digitalWrite(PIN_LEDS, LOW); Serial.println("Apagado"); }
}
