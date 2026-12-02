/*
  Prueba 02 · Sensores de pH PH-4502C (T3 agua filtrada y T1 agua de servicio)
  Conexiones: conexiones.html. Monitor Serie a 115200. Cada 2 s imprime voltaje y pH.

  CALIBRAR (una sonda a la vez):
   1. Sonda en buffer pH 7. Espera 1–2 min a que el voltaje deje de moverse. Anota "V sensor" -> V7.
      (Opcional: con la sonda en pH 7 gira el potenciómetro azul del módulo hasta ~2.50 V.)
   2. Enjuaga con agua destilada y seca con cuidado (sin tallar el bulbo).
   3. Sonda en buffer pH 4. Espera y anota "V sensor" -> V4.
   4. Cambia los números de abajo, vuelve a subir y comprueba que marque 7 y 4.
   5. Copia los mismos números en firmware/tlaloc/tlaloc.ino (PH_T3_V7, PH_T3_V4, PH_T1_V7, PH_T1_V4).
*/
const float DIVISOR = 1.5;   // divisor 10k/20k

struct SondaPH { const char* nombre; int pin; float v7; float v4; };
SondaPH sondas[] = {
  //  nombre          pin  V7    V4      <- cambia V7 y V4 al calibrar
  {"T3 Filtered",   34,  1.826, 2.726},   // 25-nov: V7 medido en solución pH 7; V4 = V7 + 0.90 (pendiente ~0.30 V/pH estimada con agua de jamaica)
  {"T1 Service",    35,  1.820, 2.720},   // 25-nov: igual
};

float leerVoltaje(int pin, float& vPin) {
  uint32_t suma = 0;
  for (int i = 0; i < 40; i++) { suma += analogReadMilliVolts(pin); delay(5); }
  vPin = suma / 40.0 / 1000.0;
  return vPin * DIVISOR;
}

void setup() {
  Serial.begin(115200);
  delay(500);
  analogReadResolution(12);
  Serial.println("\n=== Prueba 02 · pH PH-4502C ===");
  Serial.println("Sonda          V pin    V sensor   pH");
}

void loop() {
  for (auto& s : sondas) {
    float vPin, v = leerVoltaje(s.pin, vPin);
    float ph = 7.0 - (v - s.v7) / ((s.v4 - s.v7) / 3.0);
    Serial.printf("%-12s  %.3f V   %.3f V    %5.2f", s.nombre, vPin, v, ph);
    if (vPin > 3.15) Serial.print("   <- muy alto: ¿falta el divisor?");
    else if (vPin < 0.05) Serial.print("   <- casi 0 V: ¿Po desconectado o sin 5V?");
    Serial.println();
  }
  Serial.println();
  delay(2000);
}
