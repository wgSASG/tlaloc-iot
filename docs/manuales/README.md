# Manuales del procesador y los sensores

| Componente | Archivo / enlace | Uso en Tlaloc |
|---|---|---|
| **ESP32** (procesador) | [`ESP32_Datasheet_Espressif.pdf`](ESP32_Datasheet_Espressif.pdf) | Hoja de datos del chip (Espressif, v5.3) |
| ESP32-WROOM-32 (módulo de la DevKit V1) | [`ESP32-WROOM-32_Datasheet_Espressif.pdf`](ESP32-WROOM-32_Datasheet_Espressif.pdf) | Pines, alimentación y Wi-Fi del módulo |
| ESP32 · manual técnico | [`ESP32_Technical_Reference_Manual_Espressif.pdf`](ESP32_Technical_Reference_Manual_Espressif.pdf) | ADC, GPIO, pull-ups internos (v5.9) |
| **HC-SR04** (nivel ×3) | [`HC-SR04_Ultrasonic_Sensor.pdf`](HC-SR04_Ultrasonic_Sensor.pdf) | Distancia = tiempo del eco × 0.0343 / 2 |
| **TIP120** (driver de bombas ×3) | [`TIP120_Darlington_onsemi.pdf`](TIP120_Darlington_onsemi.pdf) | Transistor Darlington NPN, patas B·C·E |
| **PH-4502C** (pH ×2) | Módulo genérico sin hoja oficial del fabricante | 5 V, salida analógica `Po`; calibrado en solución pH 7 (ver `pruebas/02_ph`) |
| **YF-S401** (flujo ×2) | Sensor genérico sin hoja oficial del fabricante | 5 V, salida de pulsos; factor usado 98 Hz por L/min (ver `pruebas/04_flujo`) |
| Turbidez | Simulada con 2 potenciómetros de 10 kΩ (0–20 NTU) | Siguiente versión: [DFRobot SEN0189](https://wiki.dfrobot.com/Turbidity_sensor_SKU__SEN0189) |
| Bombas sumergibles 3–5 V, interruptor de enclavamiento 8.5 mm, LEDs | Genéricos | Ver `docs/circuito/` y `pruebas/05`, `07`, `08` |

Los PDF son copias de las hojas de datos públicas de cada fabricante (Espressif, ElecFreaks, onsemi).
