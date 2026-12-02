#!/bin/bash
# Doble clic para prender el servidor de Tlaloc (broker MQTT + base de datos + página web).
# La primera vez instala lo necesario en servidor/.venv (tarda ~1 min y necesita internet).
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  echo "Primera vez: instalando dependencias en servidor/.venv ..."
  python3 -m venv .venv && .venv/bin/pip install -q --upgrade pip && .venv/bin/pip install -q -r requirements.txt || {
    echo "No se pudieron instalar las dependencias. ¿Hay internet?"; read -n 1; exit 1; }
fi
.venv/bin/python servidor.py
echo; echo "El servidor se apagó. Presiona una tecla para cerrar."; read -n 1
