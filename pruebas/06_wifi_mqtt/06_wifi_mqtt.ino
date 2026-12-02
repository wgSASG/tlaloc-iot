/*
  Prueba 06 · WiFi + MQTT con el servidor de Tlaloc (sin sensores)
  Necesita: servidor prendido en la Mac (servidor/iniciar.command) y la librería PubSubClient.
  Monitor Serie a 115200.

  Qué hace: se conecta al WiFi y al broker MQTT de la Mac, publica niveles de prueba (que suben y bajan)
  y muestra los comandos que llegan. En la página (http://localhost:5050) el chip debe decir "Online"
  y los tanques deben moverse. En Control (modo Manual) al dar Start a una bomba debe aparecer
  "<< tlaloc/p1/cmd : start" aquí. No mueve relés.
*/
#include <WiFi.h>
#include <PubSubClient.h>

// Las mismas 2 redes que el firmware: prueba la primera y, si no conecta en 20 s, la otra.
// Redes WiFi (nombre, clave, IP del servidor…) en credenciales.h — ese archivo NO se sube a GitHub.
// Primera vez: copia credenciales.ejemplo.h como credenciales.h y pon tus redes.
#include "credenciales.h"
const char* MQTT_SERVIDOR = "";

WiFiClient red;
PubSubClient mqtt(red);
bool bomba[3] = {false, false, false};

void alRecibir(char* topic, byte* d, unsigned int n) {
  String m; for (unsigned int i = 0; i < n; i++) m += (char)d[i];
  Serial.printf("  << %s : %s\n", topic, m.c_str());
  for (int b = 0; b < 3; b++) {
    String t = String("tlaloc/p") + (b + 1);
    if (String(topic) == t + "/cmd") {
      bomba[b] = (m == "start");
      mqtt.publish((t + "/state").c_str(), bomba[b] ? "running" : "off", true);
    }
  }
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("\n=== Prueba 06 · WiFi + MQTT ===");
  WiFi.mode(WIFI_STA);
  for (const Red& r : REDES) {
    WiFi.begin(r.nombre, r.clave);
    Serial.printf("Conectando a \"%s\"", r.nombre);
    for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) { delay(500); Serial.print("."); }
    if (WiFi.status() == WL_CONNECTED) { MQTT_SERVIDOR = r.servidor; break; }
    Serial.println(" no conectó.");
    WiFi.disconnect(); delay(300);
  }
  if (WiFi.status() != WL_CONNECTED) { Serial.println("\nNinguna red conectó. Revisa nombre/contraseña. El ESP32 solo usa 2.4 GHz."); return; }
  Serial.printf("\nWiFi OK · IP %s · señal %d dBm\n", WiFi.localIP().toString().c_str(), WiFi.RSSI());
  mqtt.setServer(MQTT_SERVIDOR, 1883);
  mqtt.setCallback(alRecibir);
}

unsigned long ms = 0; float fase = 0;
void loop() {
  if (WiFi.status() != WL_CONNECTED) return;
  if (!mqtt.connected()) {
    Serial.printf("MQTT %s:1883 ... ", MQTT_SERVIDOR);
    if (mqtt.connect("tlaloc-esp32", "tlaloc/esp32/status", 1, true, "offline")) {
      Serial.println("OK");
      mqtt.publish("tlaloc/esp32/status", "online", true);
      mqtt.subscribe("tlaloc/p1/cmd"); mqtt.subscribe("tlaloc/p2/cmd"); mqtt.subscribe("tlaloc/p3/cmd"); mqtt.subscribe("tlaloc/all/cmd");
    } else {
      Serial.printf("falló (%d). ¿Servidor prendido? ¿IP? ¿Firewall de macOS? ¿Misma red?\n", mqtt.state());
      delay(3000); return;
    }
  }
  mqtt.loop();
  if (millis() - ms < 3000) return;
  ms = millis(); fase += 0.3;
  float n[3] = {60 + 10 * sin(fase), 45 + 15 * sin(fase * 0.7), 70 + 8 * cos(fase)};
  const char* t[3] = {"t1", "t2", "t3"};
  for (int i = 0; i < 3; i++) mqtt.publish((String("tlaloc/") + t[i] + "/level").c_str(), String(n[i], 1).c_str());
  mqtt.publish("tlaloc/t1/ph", "7.20"); mqtt.publish("tlaloc/t3/ph", "6.90"); mqtt.publish("tlaloc/t3/ntu", "3.0");
  Serial.printf("publicado: T1 %.0f%% · T2 %.0f%% · T3 %.0f%%\n", n[0], n[1], n[2]);
}
