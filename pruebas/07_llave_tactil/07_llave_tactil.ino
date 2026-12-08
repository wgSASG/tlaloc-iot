/*
  Prueba 07 · Llave del jardín con interruptor de enclavamiento (GPIO33)
  Monitor Serie a 115200 con "Nueva línea".

  Conexión: interruptor de enclavamiento 8.5 mm (6 pines, se queda hundido).
            Pata del centro de una fila → GPIO33 · pata de la orilla de la misma fila → GND.
            Sin resistencia: el ESP32 usa su pull-up interno (INPUT_PULLUP).
            (Antes era una llave táctil de aluminio en GPIO32; se cambió el 29-nov porque fallaba.)

  QUÉ HACE:
   1. Lee el pin cada 5 ms. LOW = interruptor hundido, HIGH = suelto.
   2. Cada CAMBIO estable (≥ BOTON_MS) cuenta como una acción: abre o cierra la llave
      (en el firmware eso prende P2 o P3 según el modo). Se cierra sola a los 3 min.
   3. El estado al arrancar NO cuenta como acción.
  Comandos: v = estado del pin ahora · escanear = lee los pines libres con pull-up
            (sirve para encontrar a qué pin llegó el cable).
*/
const int PIN_BOTON = 33;               // <- igual que PIN_TOQUE en firmware/tlaloc/tlaloc.ino
const unsigned long BOTON_MS = 50;      // filtro de rebote
const unsigned long MAX_ABIERTA_MS = 180000;

bool estable = false, crudo = false, abierta = false;
unsigned long desde = 0, abiertaDesde = 0;

void setup() {
  Serial.begin(115200);
  delay(300);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  delay(5);
  estable = crudo = digitalRead(PIN_BOTON) == LOW;
  Serial.println("\n=== Prueba 07 · Llave del jardín (interruptor, GPIO33) ===");
  Serial.printf("Al arrancar el botón está %s (esto no cuenta como acción)\n", estable ? "HUNDIDO" : "suelto");
}

void loop() {
  bool cerrado = digitalRead(PIN_BOTON) == LOW;
  if (cerrado != crudo) { crudo = cerrado; desde = millis(); }
  else if (cerrado != estable && millis() - desde >= BOTON_MS) {
    estable = cerrado;
    abierta = !abierta;
    abiertaDesde = millis();
    Serial.printf("Botón %s -> llave %s\n", cerrado ? "hundido" : "suelto", abierta ? "ABIERTA" : "CERRADA");
  }
  if (abierta && millis() - abiertaDesde > MAX_ABIERTA_MS) {
    abierta = false;
    Serial.println("3 min abierta -> llave CERRADA sola");
  }

  if (Serial.available()) {
    String l = Serial.readStringUntil('\n');
    l.trim();
    if (l == "v") Serial.printf("GPIO%d = %s\n", PIN_BOTON, digitalRead(PIN_BOTON) == LOW ? "LOW (hundido)" : "HIGH (suelto)");
    if (l == "escanear") {
      const int libres[] = {13, 14, 25, 26, 27, 32, 33};   // pines que aceptan pull-up interno
      Serial.print("LOW = conectado a GND:");
      for (int p : libres) { pinMode(p, INPUT_PULLUP); delayMicroseconds(50); Serial.printf(" %d=%d", p, digitalRead(p)); }
      Serial.println();
      pinMode(PIN_BOTON, INPUT_PULLUP);
    }
  }
  delay(5);
}
