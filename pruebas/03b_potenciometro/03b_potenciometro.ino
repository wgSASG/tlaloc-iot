/*
  Prueba 03b · 2 potenciómetros = turbidez SIMULADA de T3 (GPIO36, VP) y de T1 (GPIO39, VN)
  No usamos sensor de turbidez real: cada potenciómetro de 10 kΩ representa la turbidez de un tanque.
  En la web sale con la etiqueta SIMULATED. Monitor Serie a 115200.

  Conexión de CADA potenciómetro: pata 1 → 3.3 V · pata del centro → GPIO · pata 3 → GND   (¡a 3.3 V, NO a 5 V!)
    T3 (lluvia filtrada) → GPIO36 (VP)      T1 (servicio) → GPIO39 (VN)
  Gira de un extremo al otro: debe ir de 0.0 a 20.0 NTU (NTU_POT_MAX, igual que en el firmware).
  Más de 5 NTU en T3 = el lote no cumple (la web lo marca Out y bloquea P2).
*/
const int PIN_POT_T3 = 36;         // VP, solo entrada
const int PIN_POT_T1 = 39;         // VN, solo entrada
const float NTU_POT_MAX = 20.0;

float leerNTU(int pin, float &volts) {
  uint32_t s = 0;
  for (int i = 0; i < 32; i++) { s += analogRead(pin); delay(2); }
  float raw = s / 32.0;
  volts = raw / 4095.0 * 3.3;
  return raw / 4095.0 * NTU_POT_MAX;
}

void setup() {
  Serial.begin(115200);
  delay(500);
  analogReadResolution(12);
  Serial.println("\n=== Prueba 03b · Potenciómetros (turbidez simulada T3 y T1) ===");
}

void loop() {
  float v3, v1;
  float n3 = leerNTU(PIN_POT_T3, v3);
  float n1 = leerNTU(PIN_POT_T1, v1);
  Serial.printf("T3 %.2f V · %4.1f NTU%s   |   T1 %.2f V · %4.1f NTU%s\n",
                v3, n3, n3 > 5 ? " (Out)" : "     ", v1, n1, n1 > 5 ? " (Out)" : "");
  delay(500);
}
