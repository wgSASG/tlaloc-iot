"""Lalo, el asistente de Tlaloc: respuestas armadas con los datos reales de la casa.

Cada respuesta es un diccionario:
  text     -> texto con <b> para el número clave
  tags     -> etiquetas de origen [("m","Measured"), ("c","Calculated"), ("e","Estimate"), ("g","General info")]
  src      -> de dónde sale el número
  card     -> tarjeta visual opcional (barras de tanques o comparación)
  actions  -> botones que abren la pantalla correcta
  mood     -> cara de Lalo: ok | thinking | attention | alert
"""
import json
import re

from nucleo import AHORA, BOMBAS, MOTIVOS, fmt_hora

M, C, E, G = ("m", "Measured"), ("c", "Calculated"), ("e", "Estimate"), ("g", "General info")
S = ("s", "Simulated")   # turbidez: potenciómetros, no sensor real

SUGERIDAS = ["What's in each tank?", "Why did P1 activate?", "How can we use less?",
             "How much water do we have?", "How long could our water last?", "Can we drink the filtered rainwater?",
             "How are we using rainwater?", "Is the water quality OK?"]


def _l(x):
    return "—" if x is None else f"{x:.1f} L"


def respuesta(text, tags=(), src="", card=None, actions=(), mood="ok"):
    return {"text": text, "tags": list(tags), "src": src, "card": card, "actions": list(actions), "mood": mood}


class Lalo:
    def __init__(self, sistema):
        self.s = sistema

    # ---------------------------------------------------------------- intenciones
    REGLAS = [
        (r"drink|potable|beber|tomar|safe to", "beber"),
        (r"each tank|tanks?\b|levels?|tanque|nivel", "tanques"),
        (r"how long|last|durar|dura", "duracion"),
        (r"why.*(p1|filter|transfer|move)|p1.*(run|activ|often|start)|por ?qu[eé].*p1", "por_que_p1"),
        (r"\bp2\b|\bp3\b|pump|bomba", "bombas"),
        (r"how much water|available|cu[aá]nta agua|disponible", "cuanta"),
        (r"rain ?water|using rain|rain use|lluvia", "lluvia"),
        (r"use less|save|saving|tips?|ahorr", "ahorro"),
        (r"quality|ph\b|turbid|ntu|calidad|criteria|held", "calidad"),
        (r"report|summary|week|reporte|resumen", "reporte"),
        (r"leak|fuga", "fuga"),
        (r"alert|alarm|alerta|problem", "alertas"),
        (r"mode|automatic|assisted|manual|modo", "modos"),
        (r"why|por ?qu[eé]", "por_que"),
        (r"hello|hi\b|hola|hey", "hola"),
    ]

    def preguntar(self, q):
        t = (q or "").lower().strip()
        for patron, nombre in self.REGLAS:
            if re.search(patron, t):
                try:
                    return getattr(self, nombre)()
                except Exception as e:  # noqa: BLE001
                    return respuesta(f"I could not read that data right now ({e}).", mood="alert")
        return self.no_se()

    # ---------------------------------------------------------------- respuestas
    def _estado(self):
        return self.s.estado_publico()

    def hola(self):
        st = self._estado()
        return respuesta(f"Hi! I'm Lalo, your water assistant. Right now you have <b>{_l(st['totals']['available'])}</b> "
                         "of water. Ask me about tanks, quality, usage or tips.", [C], "Level sensors HC-SR04")

    def no_se(self):
        return respuesta("I'm not sure about that one. I can answer about your tanks, water quality, pumps, usage, "
                         "reports and tips to save water. Try one of the suggested questions.",
                         mood="thinking")

    def tanques(self):
        st = self._estado()
        filas = [{"label": f"{t.upper()} {d['short']}", "pct": d["pct"], "l": d["l"], "kind": d["kind"]}
                 for t, d in st["tanks"].items()]
        return respuesta("Here's the current state:", [M], f"{st['esp32']['last'] or 'no reading yet'}",
                         card={"type": "tanks", "rows": filas},
                         actions=[{"label": "Open Water & Quality", "go": "water"}])

    def cuanta(self):
        st = self._estado()
        tt = st["totals"]
        return respuesta(f"You have <b>{_l(tt['available'])}</b> of {tt['cap']:.1f} L ({tt['pct']}%). "
                         f"Rain {_l(tt['rain'])}, service {_l(tt['service'])}. "
                         f"<b>{_l(tt['ready'])}</b> is ready to use now and {_l(tt['waiting'])} is waiting for the filter in T2.",
                         [C], "3 level sensors and tank sizes",
                         card={"type": "tanks", "rows": [{"label": f"{t.upper()} {d['short']}", "pct": d["pct"], "l": d["l"],
                                                          "kind": d["kind"]} for t, d in st["tanks"].items()]},
                         actions=[{"label": "Open Home", "go": "home"}])

    def lluvia(self):
        esta, antes = self.s.semana()
        if esta["total"] <= 0:
            return respuesta("I don't have water use from the flow sensors this week yet. When water goes out through "
                             "the outlet, F1 (rain) and F2 (all) measure it and I can compare.", [M], "Flow sensors F1, F2",
                             actions=[{"label": "Open usage", "go": "usage"}], mood="thinking")
        pct = round(esta["rain"] / esta["total"] * 100)
        d = esta["rain"] - antes["rain"]
        st = self._estado()
        t3 = st["tanks"]["t3"]["l"]
        mas = f"{abs(d):.1f} L {'more' if d >= 0 else 'less'} than last week" if antes["total"] > 0 else "no data for last week"
        card = {"type": "compare", "rows": [
            {"label": "This week", "rain": round(esta["rain"], 2), "service": round(esta["service"], 2), "total": round(esta["total"], 1)},
            {"label": "Last week", "rain": round(antes["rain"], 2), "service": round(antes["service"], 2), "total": round(antes["total"], 1)}]}
        return respuesta(f"This week you used <b>{esta['rain']:.1f} L of rainwater</b>, {pct}% of all your water and {mas}. "
                         f"T3 has <b>{_l(t3)}</b> ready for irrigation.", [M, C], "Flow sensors F1, F2 · last 7 days",
                         card=card, actions=[{"label": "Open usage", "go": "usage"}, {"label": "Weekly report", "go": "usage/reports"}])

    def duracion(self):
        esta, _ = self.s.semana()
        st = self._estado()
        listo = st["totals"]["ready"] or 0
        primera = self.s.bd.fila("SELECT MIN(ts) AS m FROM lecturas")
        dias_datos = min(7.0, (AHORA() - primera["m"]).total_seconds() / 86400) if primera and primera["m"] else 0
        por_dia = esta["total"] / max(dias_datos, 1)
        if dias_datos < 1 or por_dia < 0.05:
            return respuesta(f"You have <b>{_l(listo)}</b> ready to use, but I don't have enough use data yet "
                             "to estimate how long it lasts.", [E], "Prediction · needs a few days of flow data", mood="thinking")
        dias = listo / por_dia
        return respuesta(f"About <b>{dias:.0f} day{'s' if round(dias) != 1 else ''}</b> at your current pace "
                         f"(about {por_dia:.1f} L/day, with {listo:.1f} L ready to use).",
                         [E], "Prediction · based on your 7-day average", mood="thinking")

    def beber(self):
        return respuesta("Filtered rainwater in Tlaloc is approved for <b>irrigation, toilet flushing and cleaning</b>. "
                         "Drinking water needs lab tests for bacteria and chemicals, beyond pH and turbidity.",
                         [G], "General water-safety knowledge", mood="attention")

    def calidad(self):
        st = self._estado()
        ev, q, lim = st["evaluation"], st["quality"], st["limits"]
        partes = []
        if ev["ph"] is not None:
            frase = {"meets": "meets the set criteria", "treatment": "needs extra treatment", "out": "is out of range"}.get(ev["state"], ev["label"].lower())
            partes.append(f"The last filtered batch in T3 <b>{frase}</b>: pH {ev['ph']:.1f} "
                          f"(rule {lim['ph_min']:g} – {lim['ph_max']:g}) and {ev['ntu']:.1f} NTU (rule ≤ {lim['ntu_max']:g}), "
                          f"checked {ev['when'].lower()}.")
        else:
            partes.append(f"T3 is <b>{ev['label'].lower()}</b> right now.")
        if q["ph_t1"] is not None:
            partes.append(f"Service water (T1) pH is {q['ph_t1']:.1f}.")
        if ev["uses"]:
            partes.append("Approved for irrigation, toilet flushing and cleaning.")
        elif ev["state"] in ("treatment", "out"):
            partes.append("P2 stays locked and service water is used until a batch meets the criteria.")
        mood = "ok" if ev["state"] == "meets" else "attention"
        return respuesta(" ".join(partes), [M, S], "PH-4502C (measured) + potentiometer (simulated turbidity) in T3", mood=mood,
                         actions=[{"label": "Open Water & Quality", "go": "water/t3"}])

    def por_que_p1(self):
        hoy = AHORA().replace(hour=0, minute=0, second=0, microsecond=0)
        corridas = self.s.bd.filas("SELECT * FROM bombeos WHERE bomba='p1' AND inicio>=%s ORDER BY id", (hoy,))
        if not corridas:
            return respuesta("P1 has not run today. P1 moves rain from T2 through the filter to T3 when T2 has water "
                             "and T3 has room below its limit.", [M], "Pump log", actions=[{"label": "Open Control", "go": "control"}])
        litros = sum(c["litros"] or 0 for c in corridas)
        ult = corridas[-1]
        origenes = {c["origen"] for c in corridas}
        quien = {"automatic": "the automatic rule", "assisted": "you (Assisted mode)", "manual": "a manual start",
                 "telegram": "an approval from Telegram"}
        por = ", ".join(quien.get(o, o) for o in origenes)
        motivo = MOTIVOS.get(ult["motivo_fin"] or "", "it finished the transfer")
        txt = (f"P1 ran <b>{len(corridas)} time{'s' if len(corridas) != 1 else ''}</b> today and moved {litros:.1f} L "
               f"from T2 to T3. It was started by {por}. The last run was at {fmt_hora(ult['inicio'])} and stopped because {motivo}.")
        if len(corridas) >= 4:
            txt += " Many short runs can mean the filter is slowing down, so it is worth checking it."
        return respuesta(txt, [M], "Pump log · Control system", actions=[{"label": "Open Control", "go": "control"}],
                         mood="attention" if len(corridas) >= 4 else "ok")

    def bombas(self):
        st = self._estado()
        partes = []
        for p in BOMBAS:
            b = st["pumps"][p]
            if b["state"] == "running":
                partes.append(f"<b>{p.upper()} is running</b> ({b['route']}, {b['seconds']} s)")
            elif b["lock"]:
                partes.append(f"{p.upper()} is off · {b['lock'].lower()}")
            else:
                partes.append(f"{p.upper()} is off and ready")
        return respuesta(". ".join(partes) + f". Mode: <b>{st['mode'].title()}</b>.", [M], "Relay states from the ESP32",
                         actions=[{"label": "Open Control", "go": "control"}])

    def ahorro(self):
        esta, _ = self.s.semana()
        tips = ["Use the filtered rain in T3 first for plants, toilet and cleaning.",
                "Move rain from T2 to T3 after each rain so T2 has room for the next one.",
                "Water plants early in the morning so less water evaporates."]
        txt = "Some ideas: • " + " • ".join(tips)
        tags = [G]
        if esta["total"] > 0:
            pct = round(esta["rain"] / esta["total"] * 100)
            txt = f"This week rain covered <b>{pct}%</b> of your use. " + txt
            tags = [C, G]
        return respuesta(txt, tags, "Your usage + general tips", actions=[{"label": "Open usage", "go": "usage"}])

    def reporte(self):
        u = self.s.uso("week")
        r = u["report"]
        txt = " ".join(r["conclusions"]) + "<br><b>Suggestions:</b> " + " ".join("• " + x for x in r["suggestions"])
        return respuesta(txt, [M, C], f"{r['title']} · {r['range']}", actions=[{"label": "Open report", "go": "usage/reports"}])

    def fuga(self):
        a = self.s.bd.fila("SELECT * FROM alertas WHERE clave LIKE %s AND estado='active' ORDER BY id DESC LIMIT 1", ("leak_%",))
        if not a:
            return respuesta("I don't see a possible leak right now. I watch for levels that fall while all pumps are off.",
                             [C], "Level sensors · last 2 h")
        return respuesta(f"<b>{a['titulo']}</b> {a['que_paso']}. It is only suspected: please check {a['revisar'].lower()}.",
                         [C, E], a["variable"], actions=[{"label": "Open alerts", "go": "alerts"}], mood="attention")

    def alertas(self):
        st = self._estado()
        if not st["alerts"]["count"]:
            return respuesta("There are no active alerts. Everything is within limits.", [M], "Control system")
        lista = "; ".join(a["title"] for a in st["alerts"]["top"])
        return respuesta(f"There {'is' if st['alerts']['count'] == 1 else 'are'} <b>{st['alerts']['count']}</b> active: {lista}.",
                         [M], "Control system + Lalo", actions=[{"label": "Open alerts", "go": "alerts"}], mood="attention")

    def modos(self):
        st = self._estado()
        return respuesta(f"You are in <b>{st['mode'].title()}</b> mode. Automatic runs the rules by itself, Assisted asks "
                         "for your OK before moving water and Manual lets you start each pump. Safety rules are always on.",
                         [G], "How Tlaloc works", actions=[{"label": "Open Control", "go": "control"}])

    def por_que(self):
        st = self._estado()
        s = st["suggestion"]
        return respuesta(f"<b>{s['title']}.</b> {s['text']} {s['based']}.", [C], "Levels and last evaluation",
                         actions=[{"label": "Open Control", "go": "control"}])

    # ---------------------------------------------------------------- chats guardados
    def chats(self):
        filas = self.s.bd.filas("SELECT * FROM chats ORDER BY id DESC LIMIT 20")
        hoy = AHORA().date()
        return [{"id": c["id"], "title": c["titulo"],
                 "group": "TODAY" if c["ts"].date() == hoy else ("THIS WEEK" if (hoy - c["ts"].date()).days < 7 else "EARLIER")}
                for c in filas]

    def mensajes(self, chat_id):
        return [{"role": m["rol"], **json.loads(m["contenido"])}
                for m in self.s.bd.filas("SELECT * FROM mensajes WHERE chat_id=%s ORDER BY id", (chat_id,))]

    def conversar(self, q, chat_id=None):
        if not chat_id:
            chat_id = self.s.bd.ejecutar("INSERT INTO chats (ts, titulo) VALUES (%s, %s)", (AHORA(), q[:60]))
        r = self.preguntar(q)
        self.s.bd.ejecutar("INSERT INTO mensajes (chat_id, ts, rol, contenido) VALUES (%s,%s,%s,%s)",
                           (chat_id, AHORA(), "user", json.dumps({"text": q})))
        self.s.bd.ejecutar("INSERT INTO mensajes (chat_id, ts, rol, contenido) VALUES (%s,%s,%s,%s)",
                           (chat_id, AHORA(), "lalo", json.dumps(r)))
        return chat_id, r


def texto_plano(html):
    """Para Telegram: deja solo <b> y quita lo demás."""
    t = html.replace("<br>", "\n")
    return re.sub(r"<(?!/?b>)[^>]+>", "", t)

