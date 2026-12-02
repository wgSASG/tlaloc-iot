"""Servidor local de Tlaloc.

Prende tres cosas:
  1. Broker MQTT en el puerto 1883 (el ESP32 publica aquí sus lecturas y recibe los comandos).
  2. El sistema (nucleo.py): guarda en MySQL, corre las reglas y manda comandos a las bombas.
  3. La página web y su API REST en http://localhost:5050

Uso:  python3 servidor.py      (o doble clic en iniciar.command)
"""
import asyncio
import logging
import os
import socket
import sys
import threading
import time

from flask import Flask, jsonify, request, send_from_directory

import config
from lalo import SUGERIDAS, Lalo
from nucleo import Sistema
from telegram_bot import BotTelegram

AQUI = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.normpath(os.path.join(AQUI, "..", "web"))


# ------------------------------------------------------------------ broker MQTT
def arrancar_broker():
    from amqtt.broker import Broker
    cfg = {"listeners": {"default": {"type": "tcp", "bind": f"0.0.0.0:{config.PUERTO_MQTT}"}},
           "plugins": {"amqtt.plugins.authentication.AnonymousAuthPlugin": {"allow_anonymous": True}}}
    listo = threading.Event()
    error = []

    def correr():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            b = Broker(cfg, loop=loop)
            loop.run_until_complete(b.start())
        except Exception as e:  # noqa: BLE001
            error.append(e)
            listo.set()
            return
        listo.set()
        loop.run_forever()

    threading.Thread(target=correr, daemon=True).start()
    listo.wait(10)
    if error:
        raise SystemExit(f"No se pudo prender el broker MQTT en el puerto {config.PUERTO_MQTT}: {error[0]}\n"
                         "¿Hay otro servidor Tlaloc (o Mosquitto) ya prendido? Ciérralo y vuelve a intentar.")


def ip_local():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


# ------------------------------------------------------------------ app
for nombre in ("amqtt", "transitions", "werkzeug"):
    logging.getLogger(nombre).setLevel(logging.ERROR)

app = Flask(__name__, static_folder=None)
sistema = None
lalo = None
bot = None


def ok(msg="OK", **extra):
    return jsonify({"ok": True, "msg": msg, **extra})


def resultado(par):
    bien, msg = par
    return jsonify({"ok": bien, "msg": msg}), (200 if bien else 409)


@app.after_request
def cors(r):
    r.headers["Access-Control-Allow-Origin"] = "*"
    r.headers["Access-Control-Allow-Headers"] = "Content-Type"
    r.headers["Cache-Control"] = "no-store"
    return r


@app.route("/")
def raiz():
    return send_from_directory(WEB, "index.html")


@app.route("/<path:ruta>")
def archivos(ruta):
    if ruta.startswith("api/"):
        return jsonify({"ok": False, "msg": "Not found"}), 404
    return send_from_directory(WEB, ruta)


@app.get("/api/state")
def api_estado():
    return jsonify(sistema.estado_publico())


@app.get("/api/history/<t>")
def api_historial(t):
    if t not in config.TANQUES:
        return jsonify({"ok": False}), 404
    return jsonify(sistema.historial_tanque(t, request.args.get("range", "24h")))


@app.get("/api/quality")
def api_calidad():
    return jsonify(sistema.historial_calidad(request.args.get("var", "ph"), request.args.get("range", "7d")))


@app.get("/api/log")
def api_bitacora():
    return jsonify(sistema.bitacora_publica(int(request.args.get("n", 8))))


@app.get("/api/usage")
def api_uso():
    return jsonify(sistema.uso(request.args.get("period", "week"), int(request.args.get("offset", 0))))


@app.post("/api/mode")
def api_modo():
    return resultado(sistema.cambiar_modo((request.get_json(silent=True) or {}).get("mode", "")))


@app.post("/api/pumps/<p>/<accion>")
def api_bomba(p, accion):
    if accion == "start":
        return resultado(sistema.arrancar(p, "manual"))
    if accion == "stop":
        return resultado(sistema.parar(p))
    return jsonify({"ok": False, "msg": "Unknown action"}), 400


@app.post("/api/pumps/stop_all")
def api_parar_todo():
    return resultado(sistema.parar_todo())


@app.post("/api/supply")
def api_suministro():
    return resultado(sistema.llave("app"))


# ---- llave del jardín (el ESP32 decide la fuente; la app solo la abre/cierra y le da las opciones)
@app.post("/api/tap/toggle")
def api_llave():
    return resultado(sistema.llave("app"))


@app.post("/api/tap/manual")
def api_llave_manual():
    return resultado(sistema.elegir_manual((request.get_json(silent=True) or {}).get("source", "")))


@app.post("/api/tap/accept")
def api_llave_aceptar():
    return resultado(sistema.aceptar_asistida((request.get_json(silent=True) or {}).get("source")))


@app.post("/api/tap/clear")
def api_llave_limpiar():
    return resultado(sistema.limpiar_asistida("cleared by you"))


@app.post("/api/requests/<int:sid>/<accion>")
def api_solicitud(sid, accion):
    return resultado(sistema.accion_solicitud(sid, accion))


@app.get("/api/alerts")
def api_alertas():
    filas = sistema.bd.filas("SELECT * FROM alertas ORDER BY CASE WHEN estado='active' THEN 0 ELSE 1 END, id DESC LIMIT 40")
    return jsonify([sistema.alerta_publica(a) for a in filas])


@app.post("/api/alerts/<int:aid>/<accion>")
def api_alerta(aid, accion):
    return resultado(sistema.accion_alerta(aid, accion))


@app.get("/api/settings")
def api_ajustes():
    datos = sistema.ajustes_publicos()
    vinc = sistema.bd.filas("SELECT nombre FROM telegram")
    datos["telegram"] = {"enabled": bool(bot and bot.usuario), "bot": bot.usuario if bot else None,
                         "linked": [v["nombre"] for v in vinc], "error": bot.error if bot else None}
    datos["db"] = sistema.bd.corta()
    datos["tank_cap"] = config.TANQUES["t1"]["capacidad_l"]
    return jsonify(datos)


@app.post("/api/settings")
def api_guardar_ajustes():
    return resultado(sistema.guardar_ajustes(request.get_json(silent=True) or {}))


@app.post("/api/telegram/code")
def api_codigo():
    if not (bot and bot.usuario):
        return jsonify({"ok": False, "msg": "Telegram bot is off: add the token in servidor/config.py"}), 409
    return ok(code=sistema.codigo_telegram(), bot=bot.usuario)


@app.post("/api/telegram/unlink")
def api_desvincular():
    sistema.bd.ejecutar("DELETE FROM telegram")
    return ok("Unlinked")


@app.get("/api/lalo/chats")
def api_chats():
    return jsonify({"chats": lalo.chats(), "suggested": SUGERIDAS})


@app.get("/api/lalo/chats/<int:cid>")
def api_chat(cid):
    return jsonify(lalo.mensajes(cid))


@app.post("/api/lalo/ask")
def api_preguntar():
    d = request.get_json(silent=True) or {}
    q = (d.get("q") or "").strip()[:300]
    if not q:
        return jsonify({"ok": False, "msg": "Empty question"}), 400
    cid, r = lalo.conversar(q, d.get("chat"))
    return jsonify({"ok": True, "chat": cid, "answer": r})


def main():
    global sistema, lalo, bot
    os.chdir(AQUI)
    print("=" * 64)
    print(" TLALOC · servidor local")
    print("=" * 64)
    arrancar_broker()
    print(f" Broker MQTT ............ puerto {config.PUERTO_MQTT}")
    sistema = Sistema()
    print(f" Base de datos .......... {sistema.bd.descripcion()}")
    sistema.conectar_mqtt()
    sistema.arrancar_hilos()
    lalo = Lalo(sistema)
    bot = BotTelegram(sistema, lalo)
    if bot.arrancar():
        print(f" Telegram ............... @{bot.usuario}")
    else:
        print(" Telegram ............... apagado" + (f" ({bot.error})" if bot.error else " (sin token en config.py)"))
    time.sleep(0.5)
    sistema.publicar_config()
    ip = ip_local()
    print("-" * 64)
    print(f" Página web ............. http://localhost:{config.PUERTO_WEB}")
    print(f"   desde el celular ..... http://{ip}:{config.PUERTO_WEB}  (misma red WiFi)")
    print(f" En el ESP32 pon ........ MQTT_SERVIDOR = \"{ip}\"")
    print("-" * 64)
    print(" Ctrl+C para apagar.\n")
    app.run(host="0.0.0.0", port=config.PUERTO_WEB, threaded=True, use_reloader=False)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
