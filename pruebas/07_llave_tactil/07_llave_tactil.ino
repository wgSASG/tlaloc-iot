/*
  Prueba 07 · Llave del jardín con sensor táctil (touch del ESP32, GPIO32 = T9)
  Monitor Serie a 115200 con "Nueva línea".

  Conexión: un cable de GPIO32 a la llave metálica (o a una lámina de aluminio pegada en la llave).
            Nada más: el ESP32 mide la capacitancia; no lleva resistencia ni GND.
            Mantén el cable corto (< 30 cm) y lejos de los cables de las bombas.

  QUÉ HACE:
   1. Al arrancar mide 2 s SIN TOCAR para sacar la base (valor en reposo).
   2. Cuando el valor baja a menos de TOQUE_RAZON × base durante TOQUE_MIN_MS, cuenta un toque.
   3. Cada toque cambia ABIERTA / CERRADA (en el firmware eso prende P2 o P3). Se cierra sola a los 3 min.
  CALIBRAR: mira "valor" sin tocar y tocando. Si los toques no se detectan, sube TOQUE_RAZON (ej. 0.80);
            si se activa solo, bájalo (ej. 0.60). Copia los números en firmware/tlaloc/tlaloc.ino.
  Comandos: b = volver a medir la base · v = mostrar valores cada 200 ms (otra vez v para quitar)
*/
const int PIN_TOQUE = 32;
float TOQUE_RAZON = 0.70;          // <- igual que en el firmware
const unsigned long TOQUE_MIN_MS = 150;
const unsigned long MAX_ABIERTA_MS = 180000;

float base = 0;
bool tocando = false, usado = false, abierta = false, verValores = false;
unsigned long desde = 0, abiertaDesde = 0, ultimoVer = 0;

float leer() {                      // promedio de 8 lecturas
  uint32_t s = 0;
  for (int i = 0; i < 8; i++) s += touchRead(PIN_TOQUE);
  return s / 8.0;
}

void medirBase() {
  Serial.println("Midiendo base 2 s: NO toques la llave...");
  float s = 0; int n = 0;
  unsigned long t = millis();
  while (millis() - t < 2000) { s += leer(); n++; delay(20); }
  base = s / n;
  Serial.printf("Base = %.0f · umbral = %.0f (%.0f %%)\n", base, base * TOQUE_RAZON, TOQUE_RAZON * 100);
  if (base < 5) Serial.println("  <- base casi 0: ¿el cable está en GPIO32?");
}

void cambiar(const char* por) {
  abierta = !abierta;
  abiertaDesde = millis();
  Serial.printf(">> LLAVE %s (%s)\n", abierta ? "ABIERTA" : "CERRADA", por);
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("\n=== Prueba 07 · Llave táctil (GPIO32) ===");
  medirBase();
}

void loop() {
  float v = leer();
  // En el ESP32 clásico el valor BAJA al tocar
  bool ahora = v < base * TOQUE_RAZON;
  if (ahora && !tocando) { tocando = true; usado = false; desde = millis(); }
  if (!ahora) tocando = false;
  if (tocando && !usado && millis() - desde >= TOQUE_MIN_MS) { usado = true; cambiar("toque"); }
  if (abierta && millis() - abiertaDesde > MAX_ABIERTA_MS) cambiar("3 min máx");

  if (verValores && millis() - ultimoVer > 200) {
    ultimoVer = millis();
    Serial.printf("valor %.0f · base %.0f · %.0f %% %s\n", v, base, v / base * 100, ahora ? "<- TOCANDO" : "");
  }
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 'b') medirBase();
    if (c == 'v') verValores = !verValores;
  }
  delay(10);
}
