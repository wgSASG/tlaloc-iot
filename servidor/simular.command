#!/bin/bash
# Doble clic para correr el simulador del ESP32 (con el servidor ya prendido).
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || { echo "Primero abre iniciar.command"; read -n 1; exit 1; }
.venv/bin/python simular_esp32.py "$@"
