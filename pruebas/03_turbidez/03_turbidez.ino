/*
  Prueba 03 · Sensor de turbidez SEN0189 (en T3, agua filtrada)
  Conexiones: conexiones.html. Monitor Serie a 115200.
  IMPORTANTE: el switch del módulo debe estar en "A" (salida analógica), no en "D".

  CALIBRAR:
   1. Sensor en agua limpia (de garrafón). Espera 30 s y anota "V sensor" -> TURBIDEZ_V_AGUA_CLARA.
   2. Agua con un poquito de tierra: el voltaje debe BAJAR y los NTU subir.
   3. Copia el número en firmware/tlaloc/tlaloc.ino.
  Ojo: este sensor es poco preciso con agua casi limpia (0–10 NTU). Sirve para distinguir
  "clara" de "turbia"; el límite de 5 NTU quizá haya que subirlo después de probarlo (Settings → Thresholds).
*/
const float DIVISOR = 1.5;
const int PIN = 36;                      // VP
float V_AGUA_CLARA = 4.20;               // <- cambia con tu medición

float ntuDe(float v) {
  float x = v + (4.20 - V_AGUA_CLARA);
  if (x >= 4.20) return 0;
  if (x <= 2.50) return 3000;
  float n = -1120.4 * x * x + 5742.3 * x - 4352.9;
  return n < 0 ? 0 : n;
}

void setup() {
  Serial.begin(115200);
  delay(500);
  analogReadResolution(12);
  Serial.println("\n=== Prueba 03 · Turbidez SEN0189 ===");
}

void loop() {
  uint32_t suma = 0;
  for (int i = 0; i < 50; i++) { suma += analogReadMilliVolts(PIN); delay(4); }
  float vPin = suma / 50.0 / 1000.0, v = vPin * DIVISOR;
  Serial.printf("V pin %.3f V · V sensor %.3f V · %.1f NTU", vPin, v, ntuDe(v));
  if (vPin < 0.05) Serial.print("   <- casi 0 V: ¿switch en D? ¿falta 5V?");
  if (vPin > 3.15) Serial.print("   <- muy alto: ¿falta el divisor?");
  Serial.println();
  delay(1000);
}
