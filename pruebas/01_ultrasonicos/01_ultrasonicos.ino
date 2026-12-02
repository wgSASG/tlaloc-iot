/*
  Prueba 01 · Sensores de nivel HC-SR04 (T1, T2, T3)
  Conexiones: conexiones.html (en esta misma carpeta). Monitor Serie a 115200.

  Conexión de cada sensor:
    VCC → +5 V · GND → GND · Trig → su GPIO directo
    Echo → 10 kΩ → [fila] → GPIO   y de esa misma fila → 20 kΩ → GND   (divisor: 5 V → 3.3 V)

  Qué hace: cada segundo mide los 3 tanques y muestra distancia, cm de agua, % y litros,
  con la MISMA calibración que el firmware (vacío 22 cm, lleno 5 cm, 2.26 L).
  También revisa el pin Echo en reposo: si está en HIGH, el cableado del divisor está mal.

  Comandos por el Monitor Serie (escribe y Enter):
    v   → guarda la distancia actual de cada tanque como VACÍO
    l   → guarda la distancia actual de cada tanque como LLENO
    c   → imprime las líneas listas para copiar al firmware
    r   → regresa a la calibración del firmware
*/
struct Nivel { const char* nombre; int trig; int echo; float vacio; float lleno; float ultima; };
Nivel sensores[] = {
  //  nombre         trig echo vacío lleno
  {"T1 Service",   17,  16,  22.0,  5.0, NAN},
  {"T2 Rain",      23,  22,  22.0,  5.0, NAN},
  {"T3 Filtered",  19,  18,  22.0,  5.0, NAN},
};
const float CAPACIDAD_L = 2.26;      // litros al 100 % (Ø 13 cm × 17 cm de agua)

float medirUna(int trig, int echo) {
  digitalWrite(trig, LOW);  delayMicroseconds(2);
  digitalWrite(trig, HIGH); delayMicroseconds(10);
  digitalWrite(trig, LOW);
  unsigned long us = pulseIn(echo, HIGH, 30000);
  return us == 0 ? NAN : us * 0.0343 / 2.0;
}

float medianaDe5(int trig, int echo, int& validas) {
  float v[5]; validas = 0;
  for (int i = 0; i < 5; i++) { float d = medirUna(trig, echo); if (!isnan(d) && d > 2 && d < 400) v[validas++] = d; delay(30); }
  if (validas == 0) return NAN;
  for (int i = 0; i < validas; i++) for (int j = i + 1; j < validas; j++) if (v[j] < v[i]) { float t = v[i]; v[i] = v[j]; v[j] = t; }
  return v[validas / 2];
}

void imprimirCalibracion() {
  Serial.println("\nCopia esto en firmware/tlaloc/tlaloc.ino (orden T1, T2, T3):");
  Serial.printf("const float DIST_VACIO_CM[3] = {%.1f, %.1f, %.1f};\n", sensores[0].vacio, sensores[1].vacio, sensores[2].vacio);
  Serial.printf("const float DIST_LLENO_CM[3] = {%.1f, %.1f, %.1f};\n\n", sensores[0].lleno, sensores[1].lleno, sensores[2].lleno);
}

void leerComandos() {
  if (!Serial.available()) return;
  char c = tolower(Serial.read());
  while (Serial.available()) Serial.read();
  if (c == 'v' || c == 'l') {
    for (auto& s : sensores) {
      if (isnan(s.ultima)) { Serial.printf("%s sin lectura: no se guardó\n", s.nombre); continue; }
      if (c == 'v') s.vacio = s.ultima; else s.lleno = s.ultima;
    }
    Serial.printf("\nGuardado como %s.\n", c == 'v' ? "VACÍO" : "LLENO");
    imprimirCalibracion();
  } else if (c == 'c') {
    imprimirCalibracion();
  } else if (c == 'r') {
    for (auto& s : sensores) { s.vacio = 22.0; s.lleno = 5.0; }
    Serial.println("\nCalibración del firmware: vacío 22 cm, lleno 5 cm.\n");
  }
}

void setup() {
  Serial.begin(115200);
  delay(500);
  for (auto& s : sensores) { pinMode(s.trig, OUTPUT); digitalWrite(s.trig, LOW); pinMode(s.echo, INPUT); }
  Serial.println("\n=== Prueba 01 · HC-SR04 ===");
  Serial.println("Comandos: v = guardar VACÍO · l = guardar LLENO · c = imprimir calibración · r = reiniciar\n");
}

void loop() {
  leerComandos();
  Serial.println("Tanque        distancia   agua      nivel    litros");
  for (auto& s : sensores) {
    if (digitalRead(s.echo) == HIGH) {   // en reposo el Echo debe estar en LOW
      Serial.printf("%-12s  Echo pegado en HIGH  <- revisa el divisor: 10 kΩ del lado del sensor, 20 kΩ a GND\n", s.nombre);
      s.ultima = NAN;
      continue;
    }
    int ok;
    float d = medianaDe5(s.trig, s.echo, ok);
    s.ultima = d;
    if (isnan(d)) {
      Serial.printf("%-12s  sin lectura  <- revisa: 5V y GND, Trig, y que el GPIO esté en la fila entre las 2 resistencias\n", s.nombre);
      continue;
    }
    float rango = s.vacio - s.lleno;
    float aguaCm = s.vacio - d;
    float pct = rango > 0.5 ? constrain(aguaCm / rango * 100.0, 0, 100) : NAN;
    Serial.printf("%-12s  %6.1f cm  %5.1f cm   %5.0f %%   %4.2f L   (%d/5 buenas)%s\n",
                  s.nombre, d, aguaCm < 0 ? 0 : aguaCm, pct, isnan(pct) ? 0 : pct / 100.0 * CAPACIDAD_L, ok,
                  d < s.lleno - 1 ? "  <- más cerca que LLENO: ¿se va a derramar?" : "");
  }
  Serial.println();
  delay(1000);
}
