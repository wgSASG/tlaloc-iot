"""Bot de Telegram de Tlaloc (fase 1 del apéndice C).

- Se prende solo si config.TELEGRAM_TOKEN tiene el token de @BotFather.
- Vincular: en la web, Settings → Notifications → "Link Telegram" da un código de 6 dígitos;
  en Telegram se manda /link 123456. Solo los chats vinculados pueden usar el bot.
- Comandos: /status /tanks /quality /alerts /report, texto libre → Lalo.
- Avisa alertas nuevas y pide OK para las solicitudes del modo Assisted (botones Authorize / Not now).
- Horas de silencio (Settings): solo llegan las alertas de seguridad.
"""
import datetime as dt
import json
import threading
import time
import urllib.request

import config
from lalo import texto_plano
from nucleo import AHORA

AYUDA = ("Commands:\n/status · overview\n/tanks · tank levels\n/quality · pH and turbidity\n"
         "/alerts · active alerts\n/report · weekly summary\nOr just ask me anything about your water.")


class BotTelegram:
    def __init__(self, sistema, lalo):
        self.s, self.lalo = sistema, lalo
        self.token = config.TELEGRAM_TOKEN.strip()
        self.usuario = None
        self.error = None

    # ---------------------------------------------------------------- API
    def api(self, metodo, **datos):
        url = f"https://api.telegram.org/bot{self.token}/{metodo}"
        cuerpo = json.dumps(datos).encode()
        req = urllib.request.Request(url, data=cuerpo, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=40) as r:
            return json.loads(r.read().decode())

    def enviar(self, chat_id, texto, botones=None):
        datos = {"chat_id": chat_id, "text": texto, "parse_mode": "HTML", "disable_web_page_preview": True}
        if botones:
            datos["reply_markup"] = {"inline_keyboard": botones}
        try:
            self.api("sendMessage", **datos)
        except Exception as e:  # noqa: BLE001
            print("Telegram: no se pudo enviar:", e)

    def vinculados(self):
        return [f["chat_id"] for f in self.s.bd.filas("SELECT chat_id FROM telegram")]

    # ---------------------------------------------------------------- arranque
    def arrancar(self):
        if not self.token:
            return False
        try:
            yo = self.api("getMe")
            self.usuario = yo["result"]["username"]
            self.s.bd.guardar_ajuste("tg_bot", self.usuario)
        except Exception as e:  # noqa: BLE001
            self.error = str(e)
            print("Telegram: el token no funcionó:", e)
            return False
        self.s.oyentes.append(self.al_aviso)
        threading.Thread(target=self.bucle, daemon=True).start()
        return True

    def bucle(self):
        ultimo = 0
        while True:
            try:
                r = self.api("getUpdates", offset=ultimo + 1, timeout=30, allowed_updates=["message", "callback_query"])
                for u in r.get("result", []):
                    ultimo = u["update_id"]
                    try:
                        self.procesar(u)
                    except Exception as e:  # noqa: BLE001
                        print("Telegram: error con un mensaje:", e)
            except Exception as e:  # noqa: BLE001
                print("Telegram: sin conexión, reintento en 10 s:", e)
                time.sleep(10)

    # ---------------------------------------------------------------- mensajes
    def procesar(self, u):
        if "callback_query" in u:
            cq = u["callback_query"]
            chat = cq["message"]["chat"]["id"]
            try:
                self.api("answerCallbackQuery", callback_query_id=cq["id"])
            except Exception:  # noqa: BLE001
                pass
            if chat not in self.vinculados():
                return
            partes = cq.get("data", "").split(":")
            if len(partes) == 3 and partes[0] == "req":
                ok, msg = self.s.accion_solicitud(int(partes[1]), "authorize" if partes[2] == "ok" else "decline", "telegram")
                self.enviar(chat, ("Done. " if ok else "") + msg)
            return
        m = u.get("message") or {}
        chat = m.get("chat", {}).get("id")
        texto = (m.get("text") or "").strip()
        if not chat or not texto:
            return
        if texto.startswith("/link"):
            return self.vincular(chat, texto, m.get("from", {}).get("first_name", ""))
        if chat not in self.vinculados():
            self.enviar(chat, "Hi! This is the Tlaloc Home bot. To use it, open the Tlaloc app → Settings → "
                              "Notifications → Link Telegram, and send me <b>/link</b> followed by the 6-digit code.")
            return
        cmd = texto.split()[0].split("@")[0].lower()
        if cmd in ("/start", "/help"):
            self.enviar(chat, AYUDA)
        elif cmd == "/status":
            self.enviar(chat, self.texto_estado())
        elif cmd == "/tanks":
            self.enviar(chat, self.texto_tanques())
        elif cmd == "/quality":
            self.enviar(chat, texto_plano(self.lalo.calidad()["text"]))
        elif cmd == "/alerts":
            self.enviar(chat, self.texto_alertas())
        elif cmd == "/report":
            self.enviar(chat, self.texto_reporte())
        else:
            r = self.lalo.preguntar(texto)
            etiqueta = " · ".join(t[1] for t in r["tags"])
            self.enviar(chat, texto_plano(r["text"]) + (f"\n<i>{etiqueta}{' · ' + r['src'] if r['src'] else ''}</i>" if etiqueta else ""))

    def vincular(self, chat, texto, nombre):
        partes = texto.split()
        codigo = self.s.bd.ajuste("tg_code")
        hasta = self.s.bd.ajuste("tg_code_until")
        vigente = hasta and dt.datetime.strptime(hasta, "%Y-%m-%d %H:%M:%S") > AHORA()
        if len(partes) == 2 and codigo and vigente and partes[1] == codigo:
            if chat not in self.vinculados():
                self.s.bd.ejecutar("INSERT INTO telegram (chat_id, nombre, ts) VALUES (%s,%s,%s)", (chat, nombre[:80], AHORA()))
            self.s.bd.guardar_ajuste("tg_code", "")
            self.enviar(chat, "Linked! You will get alerts and approvals here.\n\n" + AYUDA)
        else:
            self.enviar(chat, "That code is not valid or expired. Make a new one in Settings → Notifications.")

    # ---------------------------------------------------------------- textos
    def texto_estado(self):
        st = self.s.estado_publico()
        tt, tk = st["totals"], st["tanks"]
        pct_lluvia = round(tt["rain"] / tt["available"] * 100) if tt["available"] else 0
        bombas = "running: " + ", ".join(st["running"]) if st["running"] else "OK"
        return (f"<b>Available: {tt['available']} L</b> ({pct_lluvia}% rain)\n"
                f"T1 Service {tk['t1']['pct']}% · T2 Rain {tk['t2']['pct']}% · T3 Filtered {tk['t3']['pct']}%\n"
                f"Pumps {bombas} · Mode: {st['mode'].title()}\n"
                f"{st['alerts']['count']} alert{'s' if st['alerts']['count'] != 1 else ''} · /alerts")

    def texto_tanques(self):
        st = self.s.estado_publico()
        filas = [f"{t.upper()} {d['name']}: <b>{d['l']} L</b> ({d['pct']}%) · {d['status']}" for t, d in st["tanks"].items()]
        return "\n".join(filas) + f"\n<i>Measured · {st['esp32']['last']}</i>"

    def texto_alertas(self):
        filas = self.s.bd.filas("SELECT * FROM alertas WHERE estado='active' ORDER BY id DESC LIMIT 5")
        if not filas:
            return "No active alerts. Everything is within limits."
        return "\n\n".join(self.formato_alerta(a) for a in filas)

    def texto_reporte(self):
        u = self.s.uso("week")
        r, k = u["report"], u["kpi"]
        return (f"<b>{r['title']} · {r['range']}</b>\nYou used {k['total']} L, {k['rain_pct']}% from rain.\n"
                + texto_plano(" ".join(r["conclusions"])) + "\n" + "\n".join("• " + x for x in r["suggestions"]))

    def formato_alerta(self, a):
        partes = [f"<b>{a['titulo']}</b>"]
        if a["que_paso"]:
            partes.append(a["que_paso"] + ("." if not a["que_paso"].endswith(".") else ""))
        if a["detalle"]:
            partes.append(a["detalle"])
        if a["etiqueta"] == "suspected":
            partes.append("Suspected, please check.")
        return "\n".join(partes)

    # ---------------------------------------------------------------- avisos del sistema
    def silencio(self):
        try:
            desde = dt.datetime.strptime(self.s.aj("quiet_from"), "%H:%M").time()
            hasta = dt.datetime.strptime(self.s.aj("quiet_to"), "%H:%M").time()
        except ValueError:
            return False
        ahora = AHORA().time()
        return (desde <= ahora or ahora < hasta) if desde > hasta else (desde <= ahora < hasta)

    def al_aviso(self, tipo, dato):
        chats = self.vinculados()
        if not chats or not dato:
            return
        if tipo == "alerta":
            seguridad = dato["fuente"] == "control" and dato["prioridad"] == "high"
            if self.silencio() and not seguridad:
                return
            for c in chats:
                self.enviar(c, self.formato_alerta(dato))
        elif tipo == "solicitud":
            if self.silencio():
                return
            botones = [[{"text": "Authorize", "callback_data": f"req:{dato['id']}:ok"},
                        {"text": "Not now", "callback_data": f"req:{dato['id']}:no"}]]
            for c in chats:
                self.enviar(c, f"<b>Lalo needs your OK</b>\n{dato['titulo']}\n{dato['detalle']}", botones)

