"""Corazón del servidor Tlaloc.

- Recibe por MQTT lo que publica el ESP32 (tlaloc/t1/level, tlaloc/p2/state, ...).
- Guarda una fila en MySQL cada GUARDAR_CADA_S segundos.
- Corre las reglas: evaluación de lotes en T3, solicitudes de Lalo (modo Assisted),
  reglas automáticas (modo Automatic), fugas, ESP32 desconectado.
- Manda comandos a las bombas (tlaloc/p1/cmd ← start). Las reglas de seguridad
  las vuelve a revisar el ESP32 antes de obedecer.
"""
import collections
import datetime as dt
import random
import threading
import time

import paho.mqtt.client as mqtt

import config
from db import BD

AHORA = dt.datetime.now
BOMBAS = ("p1", "p2", "p3")
NOMBRE_BOMBA = {"p1": "P1 · Filter", "p2": "P2 · Rain", "p3": "P3 · Service"}
RUTA_BOMBA = {"p1": "T2 → filter → T3", "p2": "T3 → garden tap", "p3": "T1 → garden tap"}
TANQUE_ORIGEN = {"p1": "t2", "p2": "t3", "p3": "t1"}
FUENTE = {"p2": "filtered rain", "p3": "service water"}
ASISTIDA_MIN = 10                        # la fuente aceptada en Assisted vale 10 min
MOTIVOS_LLAVE = {
    "not_approved": "the last T3 batch does not meet the criteria",
    "not_accepted": "no source was accepted for the tap in Assisted mode",
    "no_source": "no tank has water available for the tap",
    "dry_run": "the chosen tank is below its minimum level",
    "interlock": "the other supply pump was running",
    "no_level": "the level sensor had no reading",
}
MOTIVOS = {
    "tap": "the tap was closed",
    "dry_run": "its tank fell to the minimum (no dry run)",
    "full": "T3 reached its maximum (no overflow)",
    "max_time": "it reached the 3 min limit",
    "interlock": "the other supply pump was running",
    "user": "you stopped it",
    "stop_all": "Stop all pumps was pressed",
    "no_level": "the level sensor had no reading",
    "offline": "the server connection was lost",
}

AJUSTES_DEFECTO = {
    "mode": "assisted",
    "tank_min": "20", "tank_max": "90",
    "ph_min": "6.5", "ph_max": "8.5", "ntu_max": "5",
    "goal_rain_pct": "60", "goal_service_l": "5",
    "priority": "t3,t1",
    "notify_app": "1", "quiet_from": "22:00", "quiet_to": "07:00",
    "manual_source": "p3",               # fuente de la llave en modo Manual
    "assist_source": "none",             # fuente aceptada en modo Assisted
    "assist_until": "",
}

ESTADOS_EVAL = {
    "pending": ("Pending evaluation", "nt"),
    "meets": ("Meets set criteria", "ok"),
    "treatment": ("Needs extra treatment", "warn"),
    "out": ("Out of range", "bad"),
    "nodata": ("Not enough data", "nd"),
}


def r1(x):
    return None if x is None else round(x, 1)


def fmt_hora(t):
    return t.strftime("%H:%M") if t else None


def fmt_cuando(t):
    """'Today 09:52', 'Yesterday 18:05' o 'Nov 19 18:05' como en los wireframes."""
    if not t:
        return ""
    hoy = AHORA().date()
    if t.date() == hoy:
        return "Today " + t.strftime("%H:%M")
    if t.date() == hoy - dt.timedelta(days=1):
        return "Yesterday " + t.strftime("%H:%M")
    return t.strftime("%b ") + str(t.day) + t.strftime(" %H:%M")


class Sistema:
    def __init__(self):
        self.bd = BD()
        self.lock = threading.RLock()
        self.v = {}                      # últimos valores medidos
        self.bomba = {p: False for p in BOMBAS}
        self.corrida = {}                # bomba -> datos de la corrida activa
        self.origen_siguiente = {}       # bomba -> quién pidió el siguiente arranque
        self.parada_pedida = {}          # bomba -> (hora, motivo) cuando el servidor pidió parar
        self.evento_esp = {}             # bomba -> (hora, motivo) último aviso del ESP32
        self.suministro = None           # origen del suministro activo (para cambiar a P3 si P2 se queda sin agua)
        self.ultimo_msg = None
        self.ultima_lectura = None
        self.online = False
        self.buf_calidad = collections.deque(maxlen=400)
        self.f_raw_prev = {"f1": None, "f2": None}
        self.f_offset = {"f1": 0.0, "f2": 0.0}
        self.eval_pendiente_desde = None
        self.bombas_off_desde = time.time()   # cuándo se apagó la última bomba (pH confiable EVAL_ESPERA_S después)
        self.ultimo_auto_p1 = None
        self.ultima_revision_lenta = 0
        self.oyentes = []                # funciones (tipo, dato) -> avisos a Telegram
        self.mqtt = None
        self.ruta_llave = None           # lo que el ESP32 dice que daría la llave ahora (p2 | p3 | none)
        self.ultimo_toque = None         # último aviso de la llave
        self.con_ntu_t1 = self.bd.tiene_columna("lecturas", "ntu_t1")
        if not self.con_ntu_t1:
            print(" AVISO: falta la columna lecturas.ntu_t1 → corre servidor/schema.sql otra vez (con root).")

        for k, val in AJUSTES_DEFECTO.items():
            if self.bd.ajuste(k) is None:
                self.bd.guardar_ajuste(k, val)
        ult = self.bd.fila("SELECT f1_total_l, f2_total_l FROM lecturas ORDER BY id DESC LIMIT 1")
        if ult:
            self.f_offset["f1"] = ult["f1_total_l"] or 0.0
            self.f_offset["f2"] = ult["f2_total_l"] or 0.0
        self.eval = self.bd.fila("SELECT * FROM evaluaciones WHERE estado<>'pending' ORDER BY id DESC LIMIT 1")

    # ------------------------------------------------------------------ ajustes
    def aj(self, k):
        return self.bd.ajuste(k, AJUSTES_DEFECTO.get(k))

    def ajf(self, k):
        return float(self.aj(k))

    @property
    def modo(self):
        return self.aj("mode")

    # ------------------------------------------------------------------ MQTT
    def conectar_mqtt(self):
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="tlaloc-server")
        c.on_connect = lambda cl, u, f, rc, p=None: cl.subscribe("tlaloc/#")
        c.on_message = lambda cl, u, m: self.al_recibir(m.topic, m.payload.decode(errors="replace").strip())
        c.reconnect_delay_set(1, 5)
        c.connect_async("127.0.0.1", config.PUERTO_MQTT)
        c.loop_start()
        self.mqtt = c

    def publicar(self, topic, msg, retener=False):
        if self.mqtt:
            self.mqtt.publish(topic, msg, qos=1, retain=retener)

    def al_recibir(self, topic, msg):
        partes = topic.split("/")
        if len(partes) < 2 or partes[0] != "tlaloc":
            return
        quien, que = partes[1], (partes[2] if len(partes) > 2 else "")
        if (que == "cmd" or quien in ("mode", "limits", "all", "priority")
                or (quien == "tap" and que in ("manual", "assist")) or (quien == "t3" and que == "eval")):
            return  # son mensajes que publica el propio servidor, no el ESP32
        ahora = AHORA()
        with self.lock:
            if quien == "esp32" and que == "status":
                self.online = msg == "online"
                if msg == "online":
                    self.ultimo_msg = ahora
                return
            self.ultimo_msg = ahora
            self.online = True
            try:
                if quien in ("t1", "t2", "t3") and que == "level":
                    self.v[quien + "_pct"] = max(0.0, min(100.0, float(msg)))
                elif quien in ("t1", "t2", "t3") and que == "dist":
                    self.v[quien + "_cm"] = float(msg)
                elif quien in ("t1", "t3") and que == "ph":
                    self.v["ph_" + quien] = float(msg)
                    if quien == "t3":
                        self.buf_calidad.append((time.time(), "ph", float(msg)))
                elif quien == "t3" and que == "ntu":
                    self.v["ntu_t3"] = float(msg)
                    self.buf_calidad.append((time.time(), "ntu", float(msg)))
                elif quien == "t1" and que == "ntu":
                    self.v["ntu_t1"] = float(msg)      # potenciómetro: turbidez SIMULADA del agua de servicio
                elif quien == "tap" and que == "event":
                    self._evento_llave(msg)
                elif quien == "tap" and que == "route":
                    self.ruta_llave = msg if msg in ("p2", "p3") else "none"
                elif quien in ("f1", "f2") and que == "flow":
                    self.v[quien + "_lmin"] = float(msg)
                elif quien in ("f1", "f2") and que == "total":
                    self._total_flujo(quien, float(msg))
                elif quien in BOMBAS and que == "state":
                    self._estado_bomba(quien, msg == "running")
                elif quien == "event":
                    self._evento_esp(msg)
            except ValueError:
                pass  # "nan" u otro texto: se ignora esa lectura
            self.ultima_lectura = ahora

    def _total_flujo(self, f, crudo):
        prev = self.f_raw_prev[f]
        if prev is not None and crudo < prev - 0.005:   # el ESP32 se reinició: el contador volvió a 0
            self.f_offset[f] += prev
        self.f_raw_prev[f] = crudo
        self.v[f + "_total"] = self.f_offset[f] + crudo

    def litros(self, t):
        pct = self.v.get(t + "_pct")
        return None if pct is None else config.TANQUES[t]["capacidad_l"] * pct / 100.0

    # ------------------------------------------------------------------ llave del jardín
    def _evento_llave(self, msg):
        """Aviso de la llave: 'start p2 automatic touch' | 'stop p3 tap app' | 'refused none not_approved touch'."""
        p = msg.split()
        if len(p) < 4:
            return
        accion, bomba, detalle, quien = p[0], p[1], p[2], p[3]
        como = {"touch": "touch", "button": "tap button", "app": "app button", "serial": "serial monitor", "fallback": "automatic switch"}.get(quien, quien)
        ahora = AHORA()
        if accion == "start" and bomba in ("p2", "p3"):
            self.origen_siguiente[bomba] = ("tap-" + detalle)[:20]
            texto = f"Garden tap opened ({como}): {FUENTE[bomba]} with {bomba.upper()} · {detalle} mode"
            if quien == "fallback":
                texto = "Filtered rain ran out with the tap open: switched to service water (P3)"
            self.bitacora("tap", texto, "Garden tap")
            self.resolver_alerta("tap_refused")
            self.ultimo_toque = {"ts": ahora, "ok": True, "text": f"Opened · {FUENTE[bomba]} ({bomba.upper()})"}
        elif accion == "stop" and bomba in ("p2", "p3"):
            self.parada_pedida[bomba] = (ahora, "tap")
            self.bitacora("tap", f"Garden tap closed ({como})", "Garden tap")
            self.ultimo_toque = {"ts": ahora, "ok": True, "text": "Closed"}
        elif accion == "refused":
            razon = MOTIVOS_LLAVE.get(detalle, detalle)
            self.bitacora("tap", f"Garden tap gave no water ({como}): {razon}", "Garden tap")
            self.ultimo_toque = {"ts": ahora, "ok": False, "text": f"No water: {razon}"}
            revisar = {"not_accepted": "Accept the suggested source in Control → Garden tap.",
                       "not_approved": "Use service water, or wait for a filtered batch that meets the criteria.",
                       }.get(detalle, "Tank levels in Water & Quality.")
            self.alerta("tap_refused", "alert", "low", "The garden tap gave no water",
                        que_paso=f"Tap {como} at {ahora:%H:%M}: {razon}", variable=f"Mode: {self.modo.title()}",
                        revisar=revisar, fuente="control")

    def publicar_config(self):
        """Todo lo que el ESP32 necesita para decidir la fuente de la llave (retenido: le llega al reconectar)."""
        self.publicar("tlaloc/mode", self.modo, retener=True)
        self.publicar("tlaloc/limits", f"{self.aj('tank_min')},{self.aj('tank_max')}", retener=True)
        self.publicar("tlaloc/priority", self.aj("priority").split(",")[0], retener=True)
        self.publicar("tlaloc/tap/manual", self.aj("manual_source"), retener=True)
        self.publicar("tlaloc/tap/assist", self.asistida() or "none", retener=True)
        self.publicar("tlaloc/t3/eval", self.eval["estado"] if self.eval else "nodata", retener=True)

    def asistida(self):
        """Fuente aceptada en Assisted si sigue vigente (p2 | p3 | None)."""
        src, hasta = self.aj("assist_source"), self.aj("assist_until")
        if src not in ("p2", "p3") or not hasta:
            return None
        try:
            if dt.datetime.strptime(hasta, "%Y-%m-%d %H:%M:%S") <= AHORA():
                return None
        except ValueError:
            return None
        return src

    def minutos_asistida(self):
        hasta = self.aj("assist_until")
        try:
            return max(0, int((dt.datetime.strptime(hasta, "%Y-%m-%d %H:%M:%S") - AHORA()).total_seconds() // 60) + 1)
        except ValueError:
            return 0

    def llave(self, quien="app"):
        """Botón de la app: hace lo mismo que tocar la llave (el ESP32 decide la fuente)."""
        if not self.online:
            return False, "ESP32 offline: the tap cannot be reached"
        self.publicar("tlaloc/tap/cmd", "toggle")
        abierta = self.bomba["p2"] or self.bomba["p3"]
        return True, "Closing the tap…" if abierta else "Opening the tap…"

    def elegir_manual(self, src):
        if src not in ("p2", "p3"):
            return False, "Unknown source"
        self.bd.guardar_ajuste("manual_source", src)
        self.publicar("tlaloc/tap/manual", src, retener=True)
        self.bitacora("tap", f"Tap source set to {FUENTE[src]} ({src.upper()}) · Manual mode", "You")
        return True, f"Tap source: {FUENTE[src]}"

    def aceptar_asistida(self, src=None):
        if self.modo != "assisted":
            return False, "Accepting a source is for Assisted mode"
        src = src or self.ruta_suministro()[0]
        if src not in ("p2", "p3"):
            return False, "No source available right now"
        r = self.razon_bloqueo(src)
        if r:
            return False, r
        hasta = AHORA() + dt.timedelta(minutes=ASISTIDA_MIN)
        self.bd.guardar_ajuste("assist_source", src)
        self.bd.guardar_ajuste("assist_until", hasta.strftime("%Y-%m-%d %H:%M:%S"))
        self.publicar("tlaloc/tap/assist", src, retener=True)
        self.resolver_alerta("tap_refused")
        self.bitacora("tap", f"Lalo's suggestion accepted: the tap uses {FUENTE[src]} until {hasta:%H:%M}", "You")
        return True, f"Tap uses {FUENTE[src]} for {ASISTIDA_MIN} min"

    def limpiar_asistida(self, motivo=None):
        if self.aj("assist_source") == "none":
            return True, "Nothing to clear"
        self.bd.guardar_ajuste("assist_source", "none")
        self.bd.guardar_ajuste("assist_until", "")
        self.publicar("tlaloc/tap/assist", "none", retener=True)
        if motivo:
            self.bitacora("tap", f"Accepted tap source cleared: {motivo}", "Rules")
        return True, "Accepted source cleared"

    def revisar_asistida(self):
        src = self.aj("assist_source")
        if src not in ("p2", "p3"):
            return
        if self.modo != "assisted":
            self.limpiar_asistida("mode changed")
        elif self.asistida() is None:
            self.limpiar_asistida(f"{ASISTIDA_MIN} min passed")
        else:
            r = self.razon_bloqueo(src)
            if r and not r.startswith("Blocked") and not (self.bomba["p2"] or self.bomba["p3"]):
                self.limpiar_asistida(f"conditions changed ({r})")

    def estado_llave(self):
        abierta = "p2" if self.bomba["p2"] else ("p3" if self.bomba["p3"] else None)
        c = self.corrida.get(abierta) if abierta else None
        sug, razon = self.ruta_suministro()
        if sug == "p2":
            l3 = self.litros("t3")
            texto = f"T3 has {l3:.1f} L and the last batch meets the criteria." if l3 is not None else "The last T3 batch meets the criteria."
        elif sug == "p3":
            r2 = self.razon_bloqueo("p2")
            texto = f"Filtered rain is not available ({r2[0].lower() + r2[1:] if r2 else 'priority is service water'}), so service water from T1."
        else:
            texto = f"No source is available: {razon or 'no reading'}."
        u = self.ultimo_toque
        return {
            "route": (self.ruta_llave or "none") if self.online else None,
            "open": abierta, "by_tap": bool(c and str(c.get("origen", "")).startswith("tap")),
            "seconds": int((AHORA() - c["inicio"]).total_seconds()) if c else 0,
            "manual": self.aj("manual_source"),
            "assist": self.asistida(), "assist_min": self.minutos_asistida() if self.asistida() else 0,
            "suggested": sug, "suggest_text": texto,
            "last": {"text": u["text"], "ok": u["ok"], "when": fmt_cuando(u["ts"])} if u else None,
        }

    # ------------------------------------------------------------------ bombas
    def _evento_esp(self, msg):
        # formato: "p2 stop dry_run" | "p1 refused full"
        p = msg.split()
        if len(p) >= 3 and p[0] in BOMBAS:
            self.evento_esp[p[0]] = (AHORA(), p[1], p[2])
            if p[1] == "refused":
                self.alerta("refused_" + p[0] + str(int(time.time())), "alert", "low",
                            f"{p[0].upper()} did not start",
                            detalle=f"The ESP32 refused to start {p[0].upper()} because {MOTIVOS.get(p[2], p[2])}. Source: control system.",
                            fuente="control", estado="resolved")

    def _estado_bomba(self, p, corriendo):
        if self.bomba[p] == corriendo:
            return
        self.bomba[p] = corriendo
        ahora = AHORA()
        if not any(self.bomba.values()):
            self.bombas_off_desde = time.time()
        if corriendo:
            origen = self.origen_siguiente.pop(p, "manual")
            rid = self.bd.ejecutar("INSERT INTO bombeos (bomba, inicio, origen) VALUES (%s, %s, %s)", (p, ahora, origen))
            self.corrida[p] = {"id": rid, "inicio": ahora, "origen": origen,
                               "f1": self.v.get("f1_total", 0.0), "f2": self.v.get("f2_total", 0.0),
                               "t2": self.litros("t2"), "t3": self.litros("t3")}
            return
        c = self.corrida.pop(p, None)
        motivo = "stopped"
        ev = self.evento_esp.get(p)
        if ev and ev[1] == "stop" and (ahora - ev[0]).total_seconds() < 8:
            motivo = ev[2]
        pp = self.parada_pedida.pop(p, None)
        if motivo == "stopped" and pp and (ahora - pp[0]).total_seconds() < 8:
            motivo = pp[1]
        litros = None
        if c:
            if p == "p1":
                a, b = c["t2"], self.litros("t2")
                litros = max(0.0, a - b) if a is not None and b is not None else None
            elif p == "p2":                       # F1 está en la caída de T3
                litros = max(0.0, self.v.get("f1_total", 0.0) - c["f1"])
            else:                                 # F2 está en la caída de T1
                litros = max(0.0, self.v.get("f2_total", 0.0) - c["f2"])
            self.bd.ejecutar("UPDATE bombeos SET fin=%s, litros=%s, motivo_fin=%s WHERE id=%s",
                             (ahora, litros, motivo, c["id"]))
        lt = f"{litros:.1f} L" if litros is not None else "water"
        if p == "p1":
            self.bitacora("transfer", f"P1 moved {lt} from T2 through the filter to T3", "Control system")
            self.eval_pendiente_desde = time.time()
            self.registrar_eval("pending", None, None, 0, silencioso=True)
        else:
            fuente = "filtered rain (T3)" if p == "p2" else "service water (T1)"
            self.bitacora("pump", f"{p.upper()} supplied {lt} of {fuente} to the garden tap", "Control system")
        if motivo in ("dry_run", "full", "max_time", "no_level"):
            titulos = {"dry_run": "Dry-run stop", "full": "Overflow stop", "max_time": "Time limit stop", "no_level": "Sensor stop"}
            tanque = TANQUE_ORIGEN[p].upper() if motivo != "full" else "T3"
            texto = f"{p.upper()} stopped by itself because {MOTIVOS[motivo]}."
            if motivo == "dry_run":
                texto = f"{tanque} reached {self.aj('tank_min')}%. {p.upper()} stopped by itself to protect the pump."
            # Automatic/Assisted: si P2 se quedó sin agua durante un suministro, cambiar a servicio (P3)
            if p == "p2" and motivo == "dry_run" and self.suministro and not self.bomba["p3"]:
                if self.razon_bloqueo("p3") is None:
                    texto += " The system switched to service water (P3)."
                    origen = self.suministro
                    threading.Timer(1.0, lambda: self._mandar("p3", "start", origen)).start()
            self.alerta(f"stop_{p}_{int(time.time())}", "alert", "high", f"{titulos[motivo]}: {p.upper()} stopped",
                        detalle=texto + " Source: control system.", fuente="control", estado="resolved")
        if p in ("p2", "p3") and not (self.bomba["p2"] or self.bomba["p3"]) and motivo != "dry_run":
            self.suministro = None

    def razon_bloqueo(self, p):
        """Por qué una bomba no puede arrancar ahora (None = puede)."""
        mn, mx = self.ajf("tank_min"), self.ajf("tank_max")
        if not self.online:
            return "ESP32 offline"
        if self.bomba[p]:
            return None
        pct = lambda t: self.v.get(t + "_pct")
        if p == "p1":
            if pct("t2") is None or pct("t3") is None:
                return "No level reading"
            if pct("t2") < mn:
                return f"T2 below {mn:g}% (no dry run)"
            if pct("t3") >= mx:
                return f"T3 at {mx:g}% (no overflow)"
        if p == "p2":
            if self.bomba["p3"]:
                return "Blocked: P3 is running"
            if pct("t3") is None:
                return "No level reading"
            if pct("t3") < mn:
                return f"T3 below {mn:g}% (no dry run)"
            if not self.eval or self.eval["estado"] != "meets":
                st = ESTADOS_EVAL[self.eval["estado"]][0] if self.eval else "Not evaluated yet"
                return f"T3 batch: {st.lower()}"
        if p == "p3":
            if self.bomba["p2"]:
                return "Blocked: P2 is running"
            if pct("t1") is None:
                return "No level reading"
            if pct("t1") < mn:
                return f"T1 below {mn:g}% (no dry run)"
        return None

    def _mandar(self, p, accion, origen="manual", motivo="user"):
        with self.lock:
            if accion == "start":
                self.origen_siguiente[p] = origen
                if p in ("p2", "p3") and origen != "manual":
                    self.suministro = origen
            else:
                self.parada_pedida[p] = (AHORA(), motivo)
        self.publicar(f"tlaloc/{p}/cmd", accion)

    def arrancar(self, p, origen="manual"):
        if p not in BOMBAS:
            return False, "Unknown pump"
        if origen == "manual" and self.modo != "manual":
            return False, "Manual start only in Manual mode"
        r = self.razon_bloqueo(p)
        if r:
            return False, r
        self._mandar(p, "start", origen)
        self.bitacora("pump", f"Start requested for {p.upper()} ({origen})", "You" if origen in ("manual", "assisted") else "Rules")
        return True, f"{p.upper()} start sent"

    def parar(self, p, motivo="user"):
        self._mandar(p, "stop", motivo=motivo)
        if p in ("p2", "p3"):
            self.suministro = None
        return True, f"{p.upper()} stop sent"

    def parar_todo(self):
        for p in BOMBAS:
            self.parada_pedida[p] = (AHORA(), "stop_all")
        self.suministro = None
        self.publicar("tlaloc/all/cmd", "stop")
        self.bitacora("pump", "Stop all pumps", "You")
        return True, "Stop sent to all pumps"

    def ruta_suministro(self):
        """Regla automática: si T3 ≥ mínimo y cumple criterios → P2, si no → P3 (respeta la prioridad de Settings)."""
        orden = ["p2", "p3"] if self.aj("priority").startswith("t3") else ["p3", "p2"]
        for p in orden:
            if self.razon_bloqueo(p) is None:
                return p, None
        return None, self.razon_bloqueo(orden[0])

    def suministrar(self, origen="automatic"):
        """Antes "Supply water". Ahora la fuente la decide el ESP32: es lo mismo que tocar la llave."""
        return self.llave("app")

    def cambiar_modo(self, modo):
        if modo not in ("automatic", "assisted", "manual"):
            return False, "Unknown mode"
        anterior = self.modo
        self.bd.guardar_ajuste("mode", modo)
        self.publicar("tlaloc/mode", modo, retener=True)
        if anterior != modo:
            self.bitacora("mode", f"Mode changed: {anterior.title()} → {modo.title()}", "You")
            if modo != "assisted":
                self.bd.ejecutar("UPDATE solicitudes SET estado='expired' WHERE estado='pending'")
                self.limpiar_asistida()
        return True, f"Mode: {modo.title()}"

    # ------------------------------------------------------------------ registros
    def bitacora(self, tipo, texto, fuente):
        self.bd.ejecutar("INSERT INTO eventos (ts, tipo, texto, fuente) VALUES (%s, %s, %s, %s)",
                         (AHORA(), tipo, texto[:255], fuente))

    def alerta(self, clave, clase, prioridad, titulo, detalle=None, que_paso=None, variable=None, revisar=None,
               fuente="control", etiqueta=None, estado="active"):
        if self.bd.fila("SELECT id FROM alertas WHERE clave=%s AND estado='active'", (clave,)):
            return None
        aid = self.bd.ejecutar(
            "INSERT INTO alertas (ts, clase, clave, prioridad, titulo, detalle, que_paso, variable, revisar, fuente, etiqueta, estado)"
            " VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (AHORA(), clase, clave, prioridad, titulo, detalle, que_paso, variable, revisar, fuente, etiqueta, estado))
        self.avisar("alerta", self.bd.fila("SELECT * FROM alertas WHERE id=%s", (aid,)))
        return aid

    def resolver_alerta(self, clave):
        self.bd.ejecutar("UPDATE alertas SET estado='resolved', resuelta_ts=%s WHERE clave=%s AND estado='active'",
                         (AHORA(), clave))

    def avisar(self, tipo, dato):
        for f in list(self.oyentes):
            try:
                f(tipo, dato)
            except Exception as e:  # noqa: BLE001
                print("aviso falló:", e)

    def registrar_eval(self, estado, ph, ntu, n, silencioso=False):
        eid = self.bd.ejecutar("INSERT INTO evaluaciones (ts, estado, ph, ntu, muestras) VALUES (%s,%s,%s,%s,%s)",
                               (AHORA(), estado, ph, ntu, n))
        self.eval = self.bd.fila("SELECT * FROM evaluaciones WHERE id=%s", (eid,))
        self.publicar("tlaloc/t3/eval", estado, retener=True)   # el ESP32 lo usa para decidir si la llave da lluvia
        if silencioso:
            return
        nombre = ESTADOS_EVAL[estado][0].lower()
        if estado == "nodata":
            self.bitacora("evaluation", "Filtered batch in T3 could not be evaluated: not enough data", "Rules")
            return
        self.bitacora("evaluation", f"Filtered batch evaluated in T3: pH {ph:.1f}, {ntu:.1f} NTU → {nombre}", "Rules")
        if estado in ("treatment", "out"):
            causa = []
            if not (self.ajf("ph_min") <= ph <= self.ajf("ph_max")):
                causa.append(f"pH {ph:.1f}")
            if ntu > self.ajf("ntu_max"):
                causa.append(f"turbidity {ntu:.1f} NTU")
            c = " and ".join(causa) or "readings"
            self.bitacora("held", f"{c[0].upper() + c[1:]} in T3 → batch held, {nombre}", "Rules · alert sent")
            self.alerta("quality_t3", "alert", "high", f"T3 batch held: {c}",
                        que_paso=f"Last filtered batch: pH {ph:.1f}, {ntu:.1f} NTU",
                        variable="T3 quality · PH-4502C + turbidity potentiometer (simulated)",
                        revisar="The filter and the rain collected in T2. P2 stays locked until a batch meets the criteria.",
                        fuente="control")
        else:
            self.resolver_alerta("quality_t3")

    # ------------------------------------------------------------------ reglas
    def ph_asentado(self):
        """True si ninguna bomba corre y ya pasó EVAL_ESPERA_S desde la última (el pH ya es el real)."""
        return not any(self.bomba.values()) and time.time() - self.bombas_off_desde >= config.EVAL_ESPERA_S

    def evaluar_t3(self):
        ahora = time.time()
        ventana = [x for x in self.buf_calidad if x[0] >= ahora - config.EVAL_VENTANA_S]
        phs = [x[2] for x in ventana if x[1] == "ph"]
        ntus = [x[2] for x in ventana if x[1] == "ntu"]
        t3 = self.v.get("t3_pct")
        if t3 is None or t3 < 10 or len(phs) < config.EVAL_MIN_MUESTRAS or len(ntus) < config.EVAL_MIN_MUESTRAS:
            return "nodata", None, None, min(len(phs), len(ntus))
        ph, ntu = sum(phs) / len(phs), sum(ntus) / len(ntus)
        pmin, pmax, nmax = self.ajf("ph_min"), self.ajf("ph_max"), self.ajf("ntu_max")
        if pmin <= ph <= pmax and ntu <= nmax:
            est = "meets"
        elif pmin - 0.5 <= ph <= pmax + 0.5 and ntu <= 2 * nmax:
            est = "treatment"
        else:
            est = "out"
        return est, ph, ntu, min(len(phs), len(ntus))

    def ciclo_reglas(self):
        with self.lock:
            ahora = AHORA()
            # ESP32 conectado?
            vivo = self.ultimo_msg is not None and (ahora - self.ultimo_msg).total_seconds() < config.OFFLINE_DESPUES_S
            if self.online and not vivo:
                self.online = False
            if not self.online and self.ultimo_msg is not None and (ahora - self.ultimo_msg).total_seconds() > 60:
                self.alerta("esp32_offline", "alert", "high", "ESP32 offline",
                            que_paso=f"No readings since {self.ultimo_msg:%H:%M:%S}",
                            variable="Wi-Fi · MQTT", revisar="ESP32 power, Wi-Fi network and that the server is running",
                            fuente="control")
            if self.online:
                self.resolver_alerta("esp32_offline")
            self.bd.ejecutar("UPDATE solicitudes SET estado='expired' WHERE estado='pending' AND expira<%s", (ahora,))
            if not self.online:
                return
            # Evaluación del lote en T3
            # (solo con todas las bombas apagadas y el pH ya asentado: ver EVAL_ESPERA_S en config.py)
            espera = bool(self.eval_pendiente_desde) and self.ph_asentado()
            sin_eval = self.eval is None or (self.eval["estado"] == "pending" and not self.eval_pendiente_desde)
            if espera or (sin_eval and self.ph_asentado()):
                est, ph, ntu, n = self.evaluar_t3()
                if est != "nodata" or espera:
                    self.eval_pendiente_desde = None
                    self.registrar_eval(est, ph, ntu, n)
            self.regla_transferencia()
            self.revisar_asistida()
            if time.time() - self.ultima_revision_lenta > 60:
                self.ultima_revision_lenta = time.time()
                self.reglas_lentas()

    def propuesta_transferencia(self):
        """Cuánta lluvia se puede pasar de T2 a T3 sin salir de los límites."""
        t2, t3 = self.litros("t2"), self.litros("t3")
        if t2 is None or t3 is None:
            return None
        cap = config.TANQUES["t3"]["capacidad_l"]
        piso = config.TANQUES["t2"]["capacidad_l"] * self.ajf("tank_min") / 100
        techo = cap * self.ajf("tank_max") / 100
        litros = min(t2 - piso, techo - t3)
        if litros < 0.3:
            return None
        seg = round(litros / config.CAUDAL_BOMBA_LMIN * 60)
        return {"litros": round(litros, 1), "t2": round(t2, 1), "room": round(techo - t3, 1), "seg": seg}

    def regla_transferencia(self):
        if self.bomba["p1"] or self.razon_bloqueo("p1"):
            return
        prop = self.propuesta_transferencia()
        if not prop:
            return
        if self.modo == "automatic":
            if self.ultimo_auto_p1 and time.time() - self.ultimo_auto_p1 < 120:
                return
            self.ultimo_auto_p1 = time.time()
            self._mandar("p1", "start", "automatic")
            self.bitacora("pump", f"Automatic rule: P1 started to move {prop['litros']} L from T2 to T3", "Rules")
        elif self.modo == "assisted":
            if self.bd.fila("SELECT id FROM solicitudes WHERE estado='pending'"):
                return
            if self.bd.fila("SELECT id FROM solicitudes WHERE estado='declined' AND ts>%s",
                            (AHORA() - dt.timedelta(minutes=30),)):
                return  # se dijo "Not now" hace poco
            mx = self.aj("tank_max")
            sid = self.bd.ejecutar(
                "INSERT INTO solicitudes (ts, bomba, litros, titulo, detalle, expira) VALUES (%s,%s,%s,%s,%s,%s)",
                (AHORA(), "p1", prop["litros"], f"Run P1 to move {prop['litros']} L from T2 to T3?",
                 f"T2 has {prop['t2']} L waiting. T3 has room for {prop['room']} L before its {mx}% limit. "
                 f"P1 runs about {prop['seg']} s and stops by itself at {mx}%. T3 is evaluated again after the transfer.",
                 AHORA() + dt.timedelta(minutes=30)))
            self.avisar("solicitud", self.bd.fila("SELECT * FROM solicitudes WHERE id=%s", (sid,)))

    def reglas_lentas(self):
        ahora = AHORA()
        # Re-evaluar T3 cada 10 min por si el agua cambió (solo se registra si cambia el estado)
        if (self.eval and self.eval["estado"] != "pending" and (ahora - self.eval["ts"]).total_seconds() > 600
                and self.ph_asentado()):
            est, ph, ntu, n = self.evaluar_t3()
            if est != "nodata" and est != self.eval["estado"]:
                self.registrar_eval(est, ph, ntu, n)
        # Lluvia: T2 sube con P1 apagada
        hace = self.bd.fila("SELECT t2_l FROM lecturas WHERE ts<=%s ORDER BY ts DESC LIMIT 1",
                            (ahora - dt.timedelta(minutes=30),))
        t2 = self.litros("t2")
        if hace and hace["t2_l"] is not None and t2 is not None and t2 - hace["t2_l"] >= 0.3:
            if not self.bd.fila("SELECT id FROM eventos WHERE tipo='rain' AND ts>%s", (ahora - dt.timedelta(hours=1),)):
                self.bitacora("rain", f"Rain event: T2 +{t2 - hace['t2_l']:.1f} L in 30 min", "Level sensor")
        # Fuga sospechada: baja de nivel sin bombas
        desde = ahora - dt.timedelta(hours=config.FUGA_VENTANA_H)
        corrio = self.bd.fila("SELECT id FROM bombeos WHERE inicio>=%s OR fin>=%s OR fin IS NULL", (desde, desde))
        if not corrio:
            antes = self.bd.fila("SELECT t1_l, t2_l, t3_l FROM lecturas WHERE ts>=%s ORDER BY ts LIMIT 1", (desde,))
            primera = self.bd.fila("SELECT MIN(ts) AS m FROM lecturas")
            if antes and primera and primera["m"] and primera["m"] <= desde + dt.timedelta(minutes=5):
                for t in ("t1", "t2", "t3"):
                    a, b = antes[t + "_l"], self.litros(t)
                    if a is not None and b is not None and a - b >= config.FUGA_LITROS:
                        self.alerta(f"leak_{t}", "alert", "high", f"Possible leak in {t.upper()}?",
                                    que_paso=f"Level fell {a - b:.1f} L in {config.FUGA_VENTANA_H} h while all pumps were off",
                                    variable=f"{t.upper()} level · HC-SR04",
                                    revisar=f"Hose joints and the tank seams of {t.upper()}",
                                    fuente="lalo", etiqueta="suspected")
        # P1 arrancó muchas veces hoy
        hoy = ahora.replace(hour=0, minute=0, second=0, microsecond=0)
        n_hoy = self.bd.fila("SELECT COUNT(*) AS n FROM bombeos WHERE bomba='p1' AND inicio>=%s", (hoy,))["n"]
        sem = self.bd.fila("SELECT COUNT(*) AS n FROM bombeos WHERE bomba='p1' AND inicio>=%s AND inicio<%s",
                           (hoy - dt.timedelta(days=7), hoy))["n"]
        usual = max(2, round(sem / 7))
        if n_hoy >= 3 * usual:
            self.alerta(f"p1_often_{hoy:%Y%m%d}", "alert", "low", f"P1 started {n_hoy} times today (usual: {usual})",
                        detalle="Short runs can mean the filter is slowing down. Check if the filter needs cleaning. "
                                "Source: control system.", fuente="control")
        # Sugerencia: más agua de servicio en fin de semana
        u = self.uso_por_dia(ahora - dt.timedelta(days=14), ahora)
        fin = [d["service"] for d in u if d["fecha"].weekday() >= 5]
        sem_d = [d["service"] for d in u if d["fecha"].weekday() < 5]
        if len(fin) >= 2 and len(sem_d) >= 4:
            pf, ps = sum(fin) / len(fin), sum(sem_d) / len(sem_d)
            if ps > 0 and pf > ps * 1.3:
                self.alerta("weekend_rain", "suggestion", "high", "Water plants with filtered rain on weekends",
                            que_paso="Service water use is higher on weekends",
                            variable=f"Sat–Sun {pf:.1f} L/day vs {ps:.1f} L/day on weekdays",
                            revisar=f"About {(pf - ps) * 2:.1f} L of service water saved per week",
                            fuente="lalo", etiqueta="estimate")

    # ------------------------------------------------------------------ guardar
    def guardar_lectura(self):
        with self.lock:
            if not self.online or not self.ultima_lectura:
                return
            v = self.v
            fila = (AHORA(),
                    v.get("t1_pct"), v.get("t2_pct"), v.get("t3_pct"),
                    self.litros("t1"), self.litros("t2"), self.litros("t3"),
                    v.get("t1_cm"), v.get("t2_cm"), v.get("t3_cm"),
                    v.get("ph_t1"), v.get("ph_t3"), v.get("ntu_t3"),
                    v.get("f1_lmin"), v.get("f2_lmin"), v.get("f1_total"), v.get("f2_total"),
                    int(self.bomba["p1"]), int(self.bomba["p2"]), int(self.bomba["p3"]))
        cols = ("ts, t1_pct, t2_pct, t3_pct, t1_l, t2_l, t3_l, t1_cm, t2_cm, t3_cm, ph_t1, ph_t3, ntu_t3,"
                " f1_lmin, f2_lmin, f1_total_l, f2_total_l, p1, p2, p3")
        if self.con_ntu_t1:
            cols += ", ntu_t1"
            fila += (v.get("ntu_t1"),)
        self.bd.ejecutar(f"INSERT INTO lecturas ({cols}) VALUES (" + ",".join(["%s"] * len(fila)) + ")", fila)

    def arrancar_hilos(self):
        def bucle(f, cada):
            while True:
                try:
                    f()
                except Exception as e:  # noqa: BLE001
                    print(f"[{f.__name__}] error:", e)
                time.sleep(cada)
        threading.Thread(target=bucle, args=(self.guardar_lectura, config.GUARDAR_CADA_S), daemon=True).start()
        threading.Thread(target=bucle, args=(self.ciclo_reglas, 3), daemon=True).start()

    # ------------------------------------------------------------------ consultas para la web
    def _expr_dia(self):
        return "DATE(ts)"

    def _expr_hora(self):
        if self.bd.tipo == "mysql":
            return "CONCAT(DATE(ts), ' ', LPAD(HOUR(ts), 2, '0'), ':00')"
        return "(DATE(ts) || ' ' || substr(ts, 12, 2) || ':00')"

    def uso_por_dia(self, desde, hasta, por_hora=False):
        """Litros usados por día (u hora): lluvia = F1 (caída de T3), servicio = F2 (caída de T1), total = F1 + F2."""
        clave = self._expr_hora() if por_hora else self._expr_dia()
        filas = self.bd.filas(
            f"SELECT {clave} AS k, MIN(f1_total_l) AS f1a, MAX(f1_total_l) AS f1b, MIN(f2_total_l) AS f2a, MAX(f2_total_l) AS f2b"
            f" FROM lecturas WHERE ts>=%s AND ts<%s GROUP BY k ORDER BY k", (desde, hasta))
        out = []
        for f in filas:
            k = f["k"]
            if isinstance(k, str):
                k = dt.datetime.strptime(k, "%Y-%m-%d %H:%M" if por_hora else "%Y-%m-%d")
            elif isinstance(k, dt.date) and not isinstance(k, dt.datetime):
                k = dt.datetime.combine(k, dt.time())
            lluvia = max(0.0, (f["f1b"] or 0) - (f["f1a"] or 0))
            servicio = max(0.0, (f["f2b"] or 0) - (f["f2a"] or 0))
            out.append({"fecha": k, "rain": lluvia, "service": servicio, "total": lluvia + servicio})
        return out

    def lluvia_captada(self, desde, hasta):
        cada6 = "MOD(id, 6)=0" if self.bd.tipo == "mysql" else "(id - 6*(id/6))=0"
        filas = self.bd.filas(f"SELECT t2_l, p1 FROM lecturas WHERE ts>=%s AND ts<%s AND {cada6} ORDER BY ts",
                              (desde, hasta))
        total, prev = 0.0, None
        for f in filas:
            if prev and f["t2_l"] is not None and prev["t2_l"] is not None and not f["p1"] and not prev["p1"]:
                d = f["t2_l"] - prev["t2_l"]
                if d > 0.05:
                    total += d
            prev = f
        return total

    def totales(self, desde, hasta):
        dias = self.uso_por_dia(desde, hasta)
        lluvia = sum(d["rain"] for d in dias)
        serv = sum(d["service"] for d in dias)
        return {"rain": lluvia, "service": serv, "total": lluvia + serv, "dias": dias}

    def semana(self):
        """Últimos 7 días (hoy incluido) y los 7 anteriores: misma ventana que Usage → Week."""
        ini, fin, ini_prev = self.periodo("week")
        return self.totales(ini, fin), self.totales(ini_prev, ini)

    def estado_tanque(self, t):
        pct = self.v.get(t + "_pct")
        mn, mx = self.ajf("tank_min"), self.ajf("tank_max")
        if pct is None:
            return "No reading", "nd"
        if t == "t3":
            st = self.eval["estado"] if self.eval else "nodata"
            if st == "meets":
                return "Meets criteria", "ok"
            return ESTADOS_EVAL[st]
        if pct < mn:
            return "Low", "bad"
        if t == "t2":
            if pct < 5:
                return "Empty", "nt"
            if (self.v.get("t3_pct") or 0) >= mx:
                return "Stored · T3 full", "ok"
            return "Waiting for filter", "warn"
        if pct >= mx + 5:
            return "Near full", "warn"
        return "Normal", "ok"

    def resumen_bombas(self):
        hoy = AHORA().replace(hour=0, minute=0, second=0, microsecond=0)
        out = {}
        for p in BOMBAS:
            st = self.bd.fila("SELECT COUNT(*) AS n, SUM(litros) AS l FROM bombeos WHERE bomba=%s AND inicio>=%s", (p, hoy))
            ult = self.bd.fila("SELECT * FROM bombeos WHERE bomba=%s AND fin IS NOT NULL ORDER BY id DESC LIMIT 1", (p,))
            corriendo = self.bomba[p]
            bloqueo = None if corriendo else self.razon_bloqueo(p)
            c = self.corrida.get(p)
            out[p] = {
                "name": NOMBRE_BOMBA[p], "route": RUTA_BOMBA[p],
                "state": "running" if corriendo else ("locked" if bloqueo and "Blocked" in bloqueo else "off"),
                "lock": bloqueo,
                "since": c["inicio"].isoformat() if c else None,
                "seconds": int((AHORA() - c["inicio"]).total_seconds()) if c else 0,
                "origin": c["origen"] if c else None,
                "today_runs": st["n"] or 0, "today_l": round(st["l"] or 0, 1),
                "last": {"time": fmt_hora(ult["inicio"]), "l": r1(ult["litros"]), "why": ult["motivo_fin"]} if ult else None,
                "flow": r1(self.v.get("f1_lmin")) if p == "p2" else (r1(self.v.get("f2_lmin")) if p == "p3" else None),
            }
        return out

    def eval_publica(self):
        e = self.eval
        if not e:
            return {"state": "nodata", "label": ESTADOS_EVAL["nodata"][0], "kind": "nd", "ph": None, "ntu": None,
                    "when": None, "uses": []}
        nombre, tipo = ESTADOS_EVAL[e["estado"]]
        return {"state": e["estado"], "label": nombre, "kind": tipo, "ph": e["ph"], "ntu": e["ntu"],
                "when": fmt_cuando(e["ts"]), "time": fmt_hora(e["ts"]),
                "uses": ["Irrigation", "Toilet flushing", "Cleaning"] if e["estado"] == "meets" else []}

    def solicitud_pendiente(self):
        s = self.bd.fila("SELECT * FROM solicitudes WHERE estado='pending' ORDER BY id DESC LIMIT 1")
        if not s:
            return None
        mins = max(0, int((s["expira"] - AHORA()).total_seconds() // 60))
        otro = "P2 uses a different tank" if s["bomba"] == "p1" else "the other supply pump is off"
        bloq = self.razon_bloqueo(s["bomba"])
        return {"id": s["id"], "pump": s["bomba"], "title": s["titulo"], "detail": s["detalle"],
                "can": bloq is None,
                "note": (f"{s['bomba'].upper()} can start now: {otro}. " if bloq is None else f"Locked now: {bloq}. ")
                        + f"Request expires in {mins} min.",
                "expires_min": mins}

    def sugerencia(self):
        """La sugerencia principal de Lalo para Home."""
        req = self.solicitud_pendiente()
        prop = self.propuesta_transferencia()
        mx = self.aj("tank_max")
        if req or (prop and not self.bomba["p1"] and self.modo != "automatic"):
            p = prop or {"litros": req and "some", "room": "some"}
            return {"title": "Move the rain waiting in T2 to T3",
                    "text": f"T3 has room for {p['room']} L before its {mx}% limit. This frees T2 for the next rain; "
                            f"T3 is evaluated again after the transfer.",
                    "based": f"Based on: T2 and T3 levels · last quality check {self.eval_publica().get('time') or '—'}",
                    "request": req["id"] if req else None, "q": "Why should we move rain from T2 to T3?"}
        s = self.bd.fila("SELECT * FROM alertas WHERE clase='suggestion' AND estado='active' ORDER BY id DESC LIMIT 1")
        if s:
            return {"title": s["titulo"], "text": f"{s['que_paso']}. {s['revisar']}.", "based": f"Based on: {s['variable']}",
                    "alert": s["id"], "q": "How can we use less service water?"}
        if self.eval and self.eval["estado"] in ("treatment", "out"):
            return {"title": "Hold the filtered rain in T3",
                    "text": "The last batch did not meet the criteria, so P2 is locked and service water is used instead. "
                            "Check the filter before the next transfer.",
                    "based": "Based on: last evaluation in T3", "q": "Why is the T3 batch held?"}
        return {"title": "All good for now",
                "text": "Tanks are within limits and there is nothing to move. I will suggest a transfer when rain arrives in T2.",
                "based": "Based on: live levels", "q": "What's in each tank?"}

    def estado_publico(self):
        with self.lock:
            tanques = {}
            for t, info in config.TANQUES.items():
                pct = self.v.get(t + "_pct")
                l = self.litros(t)
                st, kind = self.estado_tanque(t)
                if t == "t1":
                    partes = [f"pH {self.v['ph_t1']:.1f}"] if self.v.get("ph_t1") is not None else []
                    if self.v.get("ntu_t1") is not None:
                        partes.append(f"{self.v['ntu_t1']:.1f} NTU (simulated)")
                    clave = " · ".join(partes) if partes else "Backup source"
                elif t == "t2":
                    clave = "Raw rain · evaluated after filter"
                else:
                    clave = (f"pH {self.v['ph_t3']:.1f} · {self.v['ntu_t3']:.1f} NTU (simulated)"
                             if self.v.get("ph_t3") is not None and self.v.get("ntu_t3") is not None else "pH sensor + simulated turbidity")
                tanques[t] = {"name": info["nombre"], "short": info["corto"], "kind": info["tipo"],
                              "cap": info["capacidad_l"], "l": r1(l), "pct": None if pct is None else round(pct),
                              "cm": r1(self.v.get(t + "_cm")), "status": st, "status_kind": kind, "key": clave}
            l1, l2, l3 = (self.litros(t) or 0 for t in ("t1", "t2", "t3"))
            disponible = l1 + l2 + l3
            cap = sum(x["capacidad_l"] for x in config.TANQUES.values())
            listo = l1 + (l3 if self.eval and self.eval["estado"] == "meets" else 0)
            esta, antes = self.semana()
            vs = None
            if antes["service"] > 0.05:
                vs = round((esta["service"] - antes["service"]) / antes["service"] * 100)
            alertas = self.bd.filas("SELECT * FROM alertas WHERE estado='active' ORDER BY "
                                    "CASE WHEN prioridad='high' THEN 0 ELSE 1 END, id DESC")
            cal = lambda v, lo, hi: None if v is None else ("ok" if lo <= v <= hi else "bad")
            pmin, pmax, nmax = self.ajf("ph_min"), self.ajf("ph_max"), self.ajf("ntu_max")
            calidad = {
                "ph_t3": r1(self.v.get("ph_t3")), "ph_t3_ok": cal(self.v.get("ph_t3"), pmin, pmax),
                "ntu_t3": r1(self.v.get("ntu_t3")), "ntu_t3_ok": cal(self.v.get("ntu_t3"), 0, nmax),
                "ph_t1": r1(self.v.get("ph_t1")), "ph_t1_ok": cal(self.v.get("ph_t1"), pmin, pmax),
                "ntu_t1": r1(self.v.get("ntu_t1")), "ntu_t1_ok": cal(self.v.get("ntu_t1"), 0, nmax),
                "ntu_t1_simulated": True,      # potenciómetros, no sensor real (T3 y T1)
                "ntu_t3_simulated": True,
            }
            corriendo = [p.upper() for p in BOMBAS if self.bomba[p]]
            pendientes = len([a for a in alertas if a["clase"] == "alert"])
            return {
                "demo": False,
                "now": AHORA().isoformat(timespec="seconds"),
                "esp32": {"online": self.online,
                          "last": self.ultima_lectura.strftime("%H:%M:%S") if self.ultima_lectura else None},
                "db": self.bd.tipo,
                "mode": self.modo,
                "tanks": tanques,
                "totals": {"available": r1(disponible), "cap": cap, "pct": round(disponible / cap * 100) if cap else 0,
                           "rain": r1(l2 + l3), "service": r1(l1), "ready": r1(listo), "waiting": r1(l2),
                           "rain_week": r1(esta["rain"]), "service_vs_last": vs},
                "quality": calidad,
                "evaluation": self.eval_publica(),
                "limits": {"tank_min": self.ajf("tank_min"), "tank_max": self.ajf("tank_max"),
                           "ph_min": pmin, "ph_max": pmax, "ntu_max": nmax},
                "pumps": self.resumen_bombas(),
                "running": corriendo,
                "flow": {"f1": r1(self.v.get("f1_lmin")), "f2": r1(self.v.get("f2_lmin"))},
                "suggestion": self.sugerencia(),
                "request": self.solicitud_pendiente(),
                "supply_route": self.ruta_suministro()[0],
                "tap": self.estado_llave(),
                "alerts": {"count": len(alertas), "alerts": pendientes,
                           "top": [self.alerta_publica(a) for a in alertas[:2]]},
            }

    def alerta_publica(self, a):
        return {"id": a["id"], "kind": a["clase"], "priority": a["prioridad"], "title": a["titulo"],
                "detail": a["detalle"], "what": a["que_paso"], "variable": a["variable"], "check": a["revisar"],
                "source": a["fuente"], "tag": a["etiqueta"], "state": a["estado"], "when": fmt_cuando(a["ts"])}

    # ---- historiales
    def _rango(self, r):
        return {"24h": dt.timedelta(hours=24), "7d": dt.timedelta(days=7), "30d": dt.timedelta(days=30)}.get(r, dt.timedelta(hours=24))

    def historial_tanque(self, t, r):
        desde = AHORA() - self._rango(r)
        filas = self.bd.filas(f"SELECT ts, {t}_l AS l FROM lecturas WHERE ts>=%s ORDER BY ts", (desde,))
        paso = max(1, len(filas) // 240)
        puntos = [{"t": f["ts"].isoformat(timespec="seconds"), "v": r1(f["l"])} for f in filas[::paso] if f["l"] is not None]
        eventos = []
        if t == "t2":
            for e in self.bd.filas("SELECT ts, texto, tipo FROM eventos WHERE ts>=%s AND tipo IN ('rain','transfer') ORDER BY ts", (desde,)):
                corto = e["texto"].replace("Rain event: ", "Rain ").split(" in ")[0] if e["tipo"] == "rain" else "P1 → T3"
                eventos.append({"t": e["ts"].isoformat(timespec="seconds"), "label": corto, "kind": e["tipo"]})
        elif t == "t3":
            for e in self.bd.filas("SELECT ts, tipo FROM eventos WHERE ts>=%s AND tipo IN ('transfer','held') ORDER BY ts", (desde,)):
                eventos.append({"t": e["ts"].isoformat(timespec="seconds"),
                                "label": "P1 → T3" if e["tipo"] == "transfer" else "Batch held", "kind": e["tipo"]})
        for a in self.bd.filas("SELECT ts, titulo FROM alertas WHERE ts>=%s AND clave=%s", (desde, "leak_" + t)):
            eventos.append({"t": a["ts"].isoformat(timespec="seconds"), "label": "level drop, pumps off", "kind": "leak"})
        return {"points": puntos, "events": eventos, "from": desde.isoformat(timespec="seconds"),
                "to": AHORA().isoformat(timespec="seconds"), "cap": config.TANQUES[t]["capacidad_l"]}

    def historial_calidad(self, var, r):
        desde = AHORA() - self._rango(r or "7d")
        cols = ("ph_t3 AS a, ph_t1 AS b" if var == "ph"
                else "ntu_t3 AS a, " + ("ntu_t1" if self.con_ntu_t1 else "NULL") + " AS b")
        filas = self.bd.filas(f"SELECT ts, {cols} FROM lecturas WHERE ts>=%s ORDER BY ts", (desde,))
        paso = max(1, len(filas) // 240)
        pts = [{"t": f["ts"].isoformat(timespec="seconds"), "a": r1(f["a"]) if var == "ntu" else (None if f["a"] is None else round(f["a"], 2)),
                "b": None if f["b"] is None else (r1(f["b"]) if var == "ntu" else round(f["b"], 2))} for f in filas[::paso]]
        return {"points": pts, "from": desde.isoformat(timespec="seconds"), "to": AHORA().isoformat(timespec="seconds")}

    def bitacora_publica(self, n=8):
        return [{"when": fmt_cuando(e["ts"]), "event": e["texto"], "source": e["fuente"], "kind": e["tipo"]}
                for e in self.bd.filas("SELECT * FROM eventos WHERE tipo IN ('transfer','evaluation','held','rain') "
                                       "ORDER BY id DESC LIMIT " + str(int(n)))]

    # ---- uso y reportes
    def periodo(self, p, offset=0):
        hoy = AHORA().replace(hour=0, minute=0, second=0, microsecond=0)
        if p == "day":
            ini = hoy - dt.timedelta(days=offset)
            return ini, ini + dt.timedelta(days=1), ini - dt.timedelta(days=1)
        if p == "month":
            fin = hoy + dt.timedelta(days=1) - dt.timedelta(days=30 * offset)
            return fin - dt.timedelta(days=30), fin, fin - dt.timedelta(days=60)
        fin = hoy + dt.timedelta(days=1) - dt.timedelta(days=7 * offset)
        return fin - dt.timedelta(days=7), fin, fin - dt.timedelta(days=14)

    def uso(self, p="week", offset=0):
        ini, fin, ini_prev = self.periodo(p, offset)
        por_hora = p == "day"
        actual = self.uso_por_dia(ini, fin, por_hora)
        previo = self.totales(ini_prev, ini)
        lluvia = sum(d["rain"] for d in actual)
        serv = sum(d["service"] for d in actual)
        total = lluvia + serv
        # rellenar días/horas vacíos para que la gráfica tenga todas las barras
        cubetas = []
        paso = dt.timedelta(hours=1) if por_hora else dt.timedelta(days=1)
        idx = {d["fecha"]: d for d in actual}
        k = ini
        while k < fin:
            d = idx.get(k, {"rain": 0.0, "service": 0.0})
            etiqueta = k.strftime("%H") if por_hora else (k.strftime("%a") if p == "week" else str(k.day))
            cubetas.append({"label": etiqueta, "date": k.date().isoformat(), "rain": round(d["rain"], 2),
                            "service": round(d["service"], 2), "weekend": k.weekday() >= 5})
            k += paso
        n = len(cubetas) or 1
        ahora = AHORA()
        sem, sem_prev = self.semana()
        meta_lluvia, meta_serv = self.ajf("goal_rain_pct"), self.ajf("goal_service_l")
        pct_lluvia_sem = round(sem["rain"] / sem["total"] * 100) if sem["total"] > 0 else 0
        dl = lluvia - previo["rain"]
        vs = round((serv - previo["service"]) / previo["service"] * 100) if previo["service"] > 0.05 else None
        rango = f"{ini:%b} {ini.day} – {(fin - dt.timedelta(days=1)).day if (fin - dt.timedelta(days=1)).month == ini.month else (fin - dt.timedelta(days=1)).strftime('%b %d')}, {ini.year}"
        if p == "day":
            rango = f"{ini:%A, %b} {ini.day}"
        prev_txt = f"vs {ini_prev:%b} {ini_prev.day} – {(ini - dt.timedelta(days=1)).day}" if p != "day" else "vs the day before"
        return {
            "period": p, "range": rango, "compare": prev_txt,
            "kpi": {"total": round(total, 1), "per_day": round(total / (n if not por_hora else 1), 1),
                    "rain": round(lluvia, 1), "rain_pct": round(lluvia / total * 100) if total > 0 else 0,
                    "rain_delta": round(dl, 1), "service": round(serv, 1), "service_vs": vs,
                    "collected": round(self.lluvia_captada(ini, fin), 1)},
            "bars": cubetas, "avg": round(total / n, 2),
            "goals": [
                {"title": f"Use at least {meta_lluvia:g}% rain", "pct": min(100, pct_lluvia_sem),
                 "text": f"{pct_lluvia_sem}% this week", "ok": pct_lluvia_sem >= meta_lluvia},
                {"title": f"Service water ≤ {meta_serv:g} L", "pct": min(100, round(sem["service"] / meta_serv * 100)) if meta_serv else 0,
                 "text": f"{sem['service']:.1f} of {meta_serv:g} L", "ok": sem["service"] <= meta_serv},
            ],
            "report": self.reporte(ini, fin, ini_prev, p),
            "has_data": total > 0 or bool(actual),
            "generated": ahora.isoformat(timespec="seconds"),
        }

    def reporte(self, ini, fin, ini_prev, p="week"):
        act = self.totales(ini, fin)
        prev = self.totales(ini_prev, ini)
        nombre = {"day": "Daily", "week": "Weekly", "month": "Monthly"}.get(p, "Weekly")
        rango = f"{ini:%b} {ini.day} – {(fin - dt.timedelta(days=1)).day}" if p != "day" else f"{ini:%b} {ini.day}"
        concl, sug = [], []
        if act["total"] <= 0:
            concl.append("There is no water use recorded in this period yet. Once the flow sensors F1 and F2 "
                         "measure water going to the outlet, the report fills in by itself.")
        else:
            pct = round(act["rain"] / act["total"] * 100)
            txt = f"Rain covered <b>{pct}%</b> of your use ({act['rain']:.1f} of {act['total']:.1f} L)."
            if prev["total"] > 0:
                pp = round(prev["rain"] / prev["total"] * 100)
                txt += " That is more than the previous period." if pct > pp else (" Same as the previous period." if pct == pp else f" The previous period was {pp}%.")
            concl.append(txt)
            if prev["service"] > 0.05:
                d = round((act["service"] - prev["service"]) / prev["service"] * 100)
                concl.append(f"Service water {'fell' if d < 0 else 'rose'} <b>{abs(d)}%</b>.")
        retenidos = self.bd.filas("SELECT ts, ph, ntu, estado FROM evaluaciones WHERE ts>=%s AND ts<%s AND estado IN ('treatment','out')",
                                  (ini, fin))
        if retenidos:
            r = retenidos[-1]
            causa = "turbidity was high" if r["ntu"] is not None and r["ntu"] > self.ajf("ntu_max") else "pH was out of range"
            concl.append(f"{len(retenidos)} batch{'es were' if len(retenidos) > 1 else ' was'} held"
                         f" (last on {r['ts']:%b} {r['ts'].day}) because {causa}.")
        fin_sem = [d for d in act["dias"] if d["fecha"].weekday() >= 5]
        if fin_sem and act["service"] > 0:
            sug.append("Water plants on weekend mornings from T3 instead of the service line.")
        for a in self.bd.filas("SELECT titulo FROM alertas WHERE estado='active' AND clase='alert' AND etiqueta='suspected'"):
            sug.append(f"Check: {a['titulo'].rstrip('?').lower()} (see alerts).")
        if self.eval and self.eval["estado"] in ("treatment", "out"):
            sug.append("Clean or check the filter before the next transfer.")
        if not sug:
            sug.append("Keep moving rain from T2 to T3 after each rain so T2 has room for the next one.")
        return {"title": f"{nombre} report", "range": rango, "conclusions": concl, "suggestions": sug}

    # ---- acciones sobre alertas y solicitudes
    def accion_alerta(self, aid, accion):
        estados = {"checked": "resolved", "normal": "dismissed", "accept": "accepted", "dismiss": "dismissed"}
        if accion not in estados:
            return False, "Unknown action"
        self.bd.ejecutar("UPDATE alertas SET estado=%s, resuelta_ts=%s WHERE id=%s", (estados[accion], AHORA(), aid))
        return True, "Saved"

    def accion_solicitud(self, sid, accion, quien="app"):
        s = self.bd.fila("SELECT * FROM solicitudes WHERE id=%s", (sid,))
        if not s or s["estado"] != "pending":
            return False, "This request is no longer pending"
        if accion == "decline":
            self.bd.ejecutar("UPDATE solicitudes SET estado='declined' WHERE id=%s", (sid,))
            return True, "Request declined"
        ok, msg = self.arrancar(s["bomba"], "telegram" if quien == "telegram" else "assisted")
        if ok:
            self.bd.ejecutar("UPDATE solicitudes SET estado='authorized' WHERE id=%s", (sid,))
        return ok, msg

    def ajustes_publicos(self):
        claves = list(AJUSTES_DEFECTO)
        return {k: self.aj(k) for k in claves}

    def guardar_ajustes(self, datos):
        validos = {"tank_min": (5, 50), "tank_max": (50, 98), "ph_min": (4, 8), "ph_max": (6, 10), "ntu_max": (0.5, 50),
                   "goal_rain_pct": (0, 100), "goal_service_l": (0, 100)}
        for k, val in datos.items():
            if k in validos:
                try:
                    x = float(val)
                except (TypeError, ValueError):
                    return False, f"{k}: not a number"
                lo, hi = validos[k]
                if not lo <= x <= hi:
                    return False, f"{k} must be between {lo} and {hi}"
                self.bd.guardar_ajuste(k, f"{x:g}")
            elif k == "mode":
                ok, msg = self.cambiar_modo(val)
                if not ok:
                    return ok, msg
            elif k in ("priority", "notify_app", "quiet_from", "quiet_to"):
                self.bd.guardar_ajuste(k, str(val)[:20])
        if "tank_min" in datos or "tank_max" in datos:
            self.publicar("tlaloc/limits", f"{self.aj('tank_min')},{self.aj('tank_max')}", retener=True)
        if "priority" in datos:
            self.publicar("tlaloc/priority", self.aj("priority").split(",")[0], retener=True)
        return True, "Settings saved"

    def codigo_telegram(self):
        codigo = f"{random.randint(0, 999999):06d}"
        self.bd.guardar_ajuste("tg_code", codigo)
        self.bd.guardar_ajuste("tg_code_until", (AHORA() + dt.timedelta(minutes=10)).strftime("%Y-%m-%d %H:%M:%S"))
        return codigo
