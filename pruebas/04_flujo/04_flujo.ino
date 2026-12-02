/*
  Prueba 04 · Sensores de flujo YF-S401 (F1 = salida de lluvia, F2 = salida general)
  Conexiones: conexiones.html. Monitor Serie a 115200.

  Cada segundo imprime pulsos, L/min y litros acumulados.
  El YF-S401 da ~5880 pulsos por litro: frecuencia (Hz) = 98 × L/min.
  Respeta la FLECHA del sensor (dirección del agua). Rango útil: 0.3–6 L/min.

  CALIBRAR (recomendado):
   1. Pasa exactamente 1 L medido (botella) por el sensor, con la bomba.
   2. Mira "pulsos totales": ese número es tus pulsos por litro. FACTOR = pulsos_por_litro / 60.
   3. Copia FACTOR en firmware/tlaloc/tlaloc.ino (FLUJO_FACTOR).
  Escribe "r" en el Monitor Serie para poner los contadores en 0.
*/
float FACTOR = 98.0;
const int PIN_F1 = 21, PIN_F2 = 4;
volatile unsigned long p1 = 0, p2 = 0;
void IRAM_ATTR isr1() { p1++; }
void IRAM_ATTR isr2() { p2++; }
unsigned long prev1 = 0, prev2 = 0, ms = 0;

void setup() {
  Serial.begin(115200);
  delay(500);
  pinMode(PIN_F1, INPUT); pinMode(PIN_F2, INPUT);
  attachInterrupt(digitalPinToInterrupt(PIN_F1), isr1, FALLING);
  attachInterrupt(digitalPinToInterrupt(PIN_F2), isr2, FALLING);
  Serial.println("\n=== Prueba 04 · Flujo YF-S401 ===  (escribe r para reiniciar)");
  ms = millis();
}

void loop() {
  if (Serial.available() && Serial.read() == 'r') { noInterrupts(); p1 = p2 = 0; interrupts(); prev1 = prev2 = 0; Serial.println("contadores en 0"); }
  if (millis() - ms < 1000) return;
  float s = (millis() - ms) / 1000.0; ms = millis();
  noInterrupts(); unsigned long a = p1, b = p2; interrupts();
  float q1 = (a - prev1) / s / FACTOR, q2 = (b - prev2) / s / FACTOR;
  prev1 = a; prev2 = b;
  Serial.printf("F1 %5.2f L/min · %.3f L (%lu pulsos)   |   F2 %5.2f L/min · %.3f L (%lu pulsos)\n",
                q1, a / (FACTOR * 60), a, q2, b / (FACTOR * 60), b);
}
