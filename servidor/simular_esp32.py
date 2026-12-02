"""Simulador del ESP32 de Tlaloc: sirve para probar servidor + página sin el hardware.

Habla MQTT igual que el firmware real (mismos topics) y aplica las mismas reglas:
  - una bomba se para si su tanque baja del mínimo (20 %)
  - P1 se para cuando T3 llega al máximo (90 %)
  - P2 y P3 nunca juntas
  - máximo 3 min por corrida
  - la llave del jardín (sensor táctil) decide la fuente igual que el firmware:
      Automatic → P2 si T3 ≥ mínimo y el lote cumple (o según la prioridad); si no, P3
      Assisted  → la fuente aceptada en la app (vale 10 min); sin aceptar no sale agua
      Manual    → la fuente elegida en la app
  - F1 = caída de T3 (lluvia filtrada), F2 = caída de T1 (servicio)
  - turbidez de T1 SIMULADA con un "potenciómetro" (0–20 NTU)

Uso (con el servidor ya prendido, en otra terminal):
  python simular_esp32.py               # simulación normal
  python simular_esp32.py --lluvia      # empieza lloviendo en T2
  python simular_esp32.py --turbia      # el agua filtrada sale turbia (para ver un lote retenido)
  python simular_esp32.py --pot 12      # turbidez simulada de T1 en 12 NTU
  python simular_esp32.py --servidor 192.168.1.50

Mientras corre, escribe en la terminal y Enter:
  t          tocar la llave (abre o cierra)
  pot 8.5    mover el potenciómetro de T1 (NTU)
  llueve     empezar una lluvia de 2 min en T2
  estado     ver modo, fuente aceptada, lote de T3 y ruta
"""
import argparse
import random
import sys
import threading
import time

import paho.mqtt.client as mqtt

CAP = 2.26              # litros por tanque
CAUDAL = 1.6            # L/min de cada bomba (TIP120 deja ~4 V en la bomba)
INTERVALO = 3.0         # cada cuánto publica, como el firmware
MAX_S = 180
ASISTIDA_S = 10 * 60    # la fuente aceptada en Assisted vale 10 min

ap = argparse.ArgumentParser()
ap.add_argument("--servidor", default="127.0.0.1")
ap.add_argument("--lluvia", action="store_true")
ap.add_argument("--turbia", action="store_true")
ap.add_argument("--pot", type=float, default=1.5, help="turbidez simulada de T1 en NTU (0–20)")
args = ap.parse_args()

nivel = {"t1": 1.8, "t2": 1.1, "t3": 1.6}           # litros
bomba = {"p1": False, "p2": False, "p3": False}
por_llave = {"p1": False, "p2": False, "p3": False}  # la prendió la llave (toque o botón de la app)
inicio = {}
total = {"f1": 0.0, "f2": 0.0}
lim = {"min": 20.0, "max": 90.0}
cfg = {"modo": "assisted", "manual": "p3", "eval": "nodata", "prio": "t3", "asistida": "none", "asistida_desde": 0.0}
pot = {"ntu": max(0.0, min(20.0, args.pot))}
ruta_publicada = [None]
lluvia_hasta = time.time() + 120 if args.lluvia else 0
proxima_lluvia = time.time() + random.uniform(600, 1200)
ph3_base = 6.9
ntu3_base = 7.8 if args.turbia else 3.2
candado = threading.RLock()

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="esp32-simulado")
c.will_set("tlaloc/esp32/status", "offline", qos=1, retain=True)


def pct(t):
    return nivel[t] / CAP * 100


def evento(txt):
    print("  evento:", txt)
    c.publish("tlaloc/event", txt, qos=1)


def poner(p, on, motivo=None):
    if bomba[p] == on:
        return
    bomba[p] = on
    if on:
        inicio[p] = time.time()
    else:
        por_llave[p] = False
        if motivo:
            evento(f"{p} stop {motivo}")
    c.publish(f"tlaloc/{p}/state", "running" if on else "off", qos=1, retain=True)
    print(f"  {p.upper()} -> {'ON' if on else 'off'}" + (f" ({motivo})" if motivo else ""))


ORIGEN = {"p1": "t2", "p2": "t3", "p3": "t1"}


def bloqueo(p):
    """Igual que bloqueo() del firmware: motivo por el que NO puede arrancar, o None."""
    if pct(ORIGEN[p]) < lim["min"]:
        return "dry_run"
    if p == "p1" and pct("t3") >= lim["max"]:
        return "full"
    if p == "p2" and bomba["p3"]:
        return "interlock"
    if p == "p3" and bomba["p2"]:
        return "interlock"
    return None


def bloqueo_llave(p):
    r = bloqueo(p)
    if r:
        return r
    if p == "p2" and cfg["eval"] != "meets":
        return "not_approved"
    return None


def asistida_vigente():
    return cfg["asistida"] != "none" and time.time() - cfg["asistida_desde"] < ASISTIDA_S


def elegir_fuente():
    """Devuelve (bomba | None, motivo). Igual que elegirFuente() del firmware."""
    m = cfg["modo"]
    if m in ("manual", "assisted"):
        if m == "assisted" and not asistida_vigente():
            return None, "not_accepted"
        p = cfg["manual"] if m == "manual" else cfg["asistida"]
        r = bloqueo_llave(p)
        return (None, r) if r else (p, None)
    orden = ["p3", "p2"] if cfg["prio"] == "t1" else ["p2", "p3"]
    for p in orden:
        if not bloqueo_llave(p):
            return p, None
    return None, "no_source"


def aviso_llave(accion, p, detalle, quien):
    # formato: "start p2 automatic touch" | "stop p3 tap app" | "refused none not_approved touch"
    m = f"{accion} {p or 'none'} {detalle} {quien}"
    print("  LLAVE >>", m)
    c.publish("tlaloc/tap/event", m, qos=1)


def accion_llave(quien):
    with candado:
        for p in ("p2", "p3"):               # si sale agua, el toque la cierra
            if bomba[p]:
                aviso_llave("stop", p, "tap", quien)
                poner(p, False, "tap")
                actualizar_ruta()
                return
        p, motivo = elegir_fuente()
        if not p:
            aviso_llave("refused", None, motivo, quien)
            return
        aviso_llave("start", p, cfg["modo"], quien)
        poner(p, True)
        por_llave[p] = True
        actualizar_ruta()


def ruta_actual():
    if bomba["p2"]:
        return "p2"
    if bomba["p3"]:
        return "p3"
    p, _ = elegir_fuente()
    return p or "none"


def actualizar_ruta(forzar=False):
    r = ruta_actual()
    if r != ruta_publicada[0] or forzar:
        ruta_publicada[0] = r
        c.publish("tlaloc/tap/route", r, qos=1, retain=True)
        print(f"  ruta de la llave: {r}  (LEDs {'verdes' if r == 'p2' else 'azules'})")


def al_mensaje(cl, u, m):
    msg = m.payload.decode().strip()
    t = m.topic
    with candado:
        if t == "tlaloc/limits":
            a, b = msg.split(",")
            lim["min"], lim["max"] = float(a), float(b)
        elif t == "tlaloc/mode" and msg in ("automatic", "assisted", "manual"):
            cfg["modo"] = msg
        elif t == "tlaloc/tap/manual" and msg in ("p2", "p3"):
            cfg["manual"] = msg
        elif t == "tlaloc/tap/assist":
            cfg["asistida"] = msg if msg in ("p2", "p3") else "none"
            cfg["asistida_desde"] = time.time()
        elif t == "tlaloc/t3/eval":
            cfg["eval"] = msg
        elif t == "tlaloc/priority" and msg in ("t3", "t1"):
            cfg["prio"] = msg
        elif t == "tlaloc/tap/cmd" and msg == "toggle":
            accion_llave("app")
            return
        elif t == "tlaloc/all/cmd" and msg == "stop":
            for p in bomba:
                poner(p, False, "stop_all" if bomba[p] else None)
        else:
            p = t.split("/")[1]
            if p in bomba and msg == "start":
                r = bloqueo(p)
                if r:
                    evento(f"{p} refused {r}")
                else:
                    poner(p, True)
            elif p in bomba and msg == "stop":
                poner(p, False, "user")
        actualizar_ruta()


def al_conectar(cl, u, f, rc, props=None):
    print("Conectado al broker MQTT")
    cl.publish("tlaloc/esp32/status", "online", qos=1, retain=True)
    cl.subscribe([(x, 1) for x in ("tlaloc/p1/cmd", "tlaloc/p2/cmd", "tlaloc/p3/cmd", "tlaloc/all/cmd", "tlaloc/limits",
                                   "tlaloc/mode", "tlaloc/tap/manual", "tlaloc/tap/assist", "tlaloc/t3/eval",
                                   "tlaloc/priority", "tlaloc/tap/cmd")])
    for p in bomba:
        cl.publish(f"tlaloc/{p}/state", "running" if bomba[p] else "off", qos=1, retain=True)
    actualizar_ruta(True)


def teclado():
    global lluvia_hasta
    for linea in sys.stdin:
        l = linea.strip().lower()
        if l in ("t", "tap", "toque"):
            accion_llave("touch")
        elif l.startswith("pot "):
            try:
                pot["ntu"] = max(0.0, min(20.0, float(l[4:])))
                print(f"  potenciómetro T1: {pot['ntu']:.1f} NTU (simulado)")
            except ValueError:
                print("  uso: pot 8.5")
        elif l == "llueve":
            lluvia_hasta = time.time() + 120
            print("  lloviendo 2 min en T2")
        elif l == "estado":
            print(f"  modo {cfg['modo']} · manual {cfg['manual']} · aceptada {cfg['asistida'] if asistida_vigente() else 'none'}"
                  f" · lote T3 {cfg['eval']} · prioridad {cfg['prio']} · ruta {ruta_actual()}")
        elif l:
            print("  comandos: t | pot N | llueve | estado")


c.on_message = al_mensaje
c.on_connect = al_conectar
c.connect(args.servidor, 1883)
c.loop_start()
threading.Thread(target=teclado, daemon=True).start()

print("Simulador ESP32 Tlaloc. Escribe t + Enter para tocar la llave. Ctrl+C para salir.")
prev = time.time()
try:
    while True:
        time.sleep(INTERVALO)
        with candado:
            ahora = time.time()
            dt = ahora - prev
            prev = ahora
            mov = CAUDAL * dt / 60.0
            f1 = f2 = 0.0
            # Física del agua
            if bomba["p1"]:
                x = min(mov, nivel["t2"])
                nivel["t2"] -= x
                nivel["t3"] += x * 0.97          # un poco se queda en el filtro
                ph3_base += (6.8 - ph3_base) * 0.1
            if bomba["p2"]:                       # F1 está en la caída de T3
                x = min(mov, nivel["t3"])
                nivel["t3"] -= x
                f1 = x / dt * 60
            if bomba["p3"]:                       # F2 está en la caída de T1
                x = min(mov, nivel["t1"])
                nivel["t1"] -= x
                f2 = x / dt * 60
            total["f1"] += f1 * dt / 60
            total["f2"] += f2 * dt / 60
            # Lluvia y agua de la red (válvula de flotador)
            if ahora > proxima_lluvia:
                lluvia_hasta = ahora + random.uniform(90, 180)
                proxima_lluvia = ahora + random.uniform(900, 1800)
            if ahora < lluvia_hasta:
                nivel["t2"] = min(CAP * 0.98, nivel["t2"] + 0.012 * dt)
            if nivel["t1"] < CAP * 0.5:
                nivel["t1"] = min(CAP * 0.7, nivel["t1"] + 0.02 * dt)
            # Reglas de seguridad (igual que el firmware)
            for p in ("p1", "p2", "p3"):
                if not bomba[p]:
                    continue
                era_llave = por_llave[p]
                if pct(ORIGEN[p]) < lim["min"]:
                    poner(p, False, "dry_run")
                    # Automatic: si la lluvia se acabó con la llave abierta, sigue con agua de servicio
                    if p == "p2" and era_llave and cfg["modo"] == "automatic" and not bloqueo_llave("p3"):
                        aviso_llave("start", "p3", "automatic", "fallback")
                        poner("p3", True)
                        por_llave["p3"] = True
                elif p == "p1" and pct("t3") >= lim["max"]:
                    poner(p, False, "full")
                elif ahora - inicio[p] > MAX_S:
                    poner(p, False, "max_time")
            if bomba["p2"] and bomba["p3"]:
                poner("p3", False, "interlock")
            actualizar_ruta()
            # Publicar como el firmware (tanque: sensor→fondo 22 cm, lleno a 5 cm)
            for t in ("t1", "t2", "t3"):
                p = max(0, min(100, pct(t) + random.uniform(-0.4, 0.4)))
                dist = 5.0 + 17.0 * (1 - p / 100)
                c.publish(f"tlaloc/{t}/level", f"{p:.1f}")
                c.publish(f"tlaloc/{t}/dist", f"{dist:.1f}")
            c.publish("tlaloc/t1/ph", f"{7.3 + random.uniform(-0.05, 0.05):.2f}")
            c.publish("tlaloc/t3/ph", f"{ph3_base + random.uniform(-0.06, 0.06):.2f}")
            c.publish("tlaloc/t3/ntu", f"{max(0, ntu3_base + random.uniform(-0.3, 0.3)):.1f}")
            c.publish("tlaloc/t1/ntu", f"{max(0, pot['ntu'] + random.uniform(-0.1, 0.1)):.1f}")   # SIMULADO
            c.publish("tlaloc/f1/flow", f"{f1:.2f}")
            c.publish("tlaloc/f2/flow", f"{f2:.2f}")
            c.publish("tlaloc/f1/total", f"{total['f1']:.3f}")
            c.publish("tlaloc/f2/total", f"{total['f2']:.3f}")
            for p in bomba:
                c.publish(f"tlaloc/{p}/state", "running" if bomba[p] else "off", retain=True)
            print(f"T1 {pct('t1'):5.1f}%  T2 {pct('t2'):5.1f}%  T3 {pct('t3'):5.1f}%  "
                  f"F1 {f1:.2f}  F2 {f2:.2f} L/min  bombas: {' '.join(p.upper() for p in bomba if bomba[p]) or '-'}"
                  f"  · {cfg['modo']} · ruta {ruta_publicada[0]}")
except KeyboardInterrupt:
    c.publish("tlaloc/esp32/status", "offline", qos=1, retain=True)
    time.sleep(0.3)
