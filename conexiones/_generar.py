#!/usr/bin/env python3
"""Genera los diagramas de conexiones de Tlaloc.

  conexiones/conexiones_tlaloc.html          diagrama completo + bombas + LEDs + plomería + material
  pruebas/0X_.../conexiones.html             guía de cada prueba con su diagrama

Uso:  python conexiones/_generar.py
Si cambias un pin, cámbialo aquí, en firmware/tlaloc/tlaloc.ino y en la prueba correspondiente.
"""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

# ------------------------------------------------------------------ placa ESP32 DevKit V1 (30 pines)
BX, BY, BW = 660, 140, 200
P0, DP = BY + 40, 36
LEFT = ["EN", "VP · 36", "VN · 39", "D34", "D35", "D32", "D33", "D25", "D26", "D27", "D14", "D12", "D13", "GND", "VIN"]
RIGHT = ["D23", "D22", "TX0", "RX0", "D21", "D19", "D18", "D5", "TX2 · 17", "RX2 · 16", "D4", "D2", "D15", "GND", "3V3"]
BH = len(LEFT) * DP + 40
py = lambda i: P0 + DP * i
LY = {n: py(i) for i, n in enumerate(LEFT)}
RY = {n: py(i) for i, n in enumerate(RIGHT)}
EVITAR = {"EN", "TX0", "RX0", "D5", "D2", "D12", "D15"}

COL = {"niv": "#2961B1", "cal": "#7A6142", "flu": "#5B8A1A", "tip": "#B07300", "tac": "#7B4FB0", "led": "#0E8A7E",
       "v5": "#D23F3F", "v3": "#E07B00", "gnd": "#1F2A3A"}
TINT = {"niv": "#E6EFFA", "cal": "#F3EDE3", "flu": "#EEF3CC", "tip": "#FDF2DC", "tac": "#F0E9F8", "led": "#E0F3F0",
        "v5": "#FCE6E6", "v3": "#FDEEDD", "gnd": "#ECEAE6"}

# ------------------------------------------------------------------ componentes
# pines: (nombre, y, pin ESP32, caja en el cable o None, carril)
# pwr: "5" = VCC/GND del riel de 5 V · "3" = 3V3 del ESP32 y GND · "tip" / "led" = texto propio · None = sin alimentación
DV = "10k / 20k"
COMP = {
    "pot3": dict(lado="L", y0=20, h=84, t="Potenciómetro 10 kΩ · T3", s="turbidez T3 SIMULADA · sin divisor", k="v3",
                 pines=[("centro", 76, "VP · 36", None, 645)], pwr="3"),
    "pot": dict(lado="L", y0=112, h=84, t="Potenciómetro 10 kΩ · T1", s="turbidez T1 SIMULADA · sin divisor", k="v3",
                pines=[("centro", 168, "VN · 39", None, 630)], pwr="3"),
    "ph3": dict(lado="L", y0=232, h=84, t="PH-4502C · pH T3", s="lluvia filtrada", k="cal",
                pines=[("Po", 288, "D34", DV, 600)], pwr="5"),
    "ph1": dict(lado="L", y0=326, h=84, t="PH-4502C · pH T1", s="agua de servicio", k="cal",
                pines=[("Po", 382, "D35", DV, 562)], pwr="5"),
    "touch": dict(lado="L", y0=420, h=84, t="Llave del jardín · interruptor", s="enclavamiento 8.5 mm · a GND", k="tac",
                  pines=[("centro", 486, "D33", None, 574)], pwr=None),
    "tip": dict(lado="L", y0=514, h=150, t="3 × TIP120 · bombas", s="ver diagrama de bombas", k="tip",
                pines=[("Base Q1 · P1", 566, "D25", "1 kΩ", 586), ("Base Q2 · P2", 598, "D26", "1 kΩ", 598),
                       ("Base Q3 · P3", 630, "D27", "1 kΩ", 610)], pwr="tip"),
    "leds": dict(lado="L", y0=674, h=84, t="LEDs de las llaves", s="NPN chico · 6 azul + 3 verde", k="led",
                 pines=[("Base NPN", 730, "D13", "1 kΩ", 622)], pwr="led"),
    "fuente": dict(lado="L", y0=768, h=86, t="Adaptador 5 V 3 A", s="jack DC en la protoboard", k="v5",
                   pines=[("GND −", 798, "GND", None, 634), ("+5 V", 830, "VIN", None, 646)], pwr=None),
    "lv2": dict(lado="R", y0=130, h=100, t="HC-SR04 · T2 Rain", s="nivel", k="niv",
                pines=[("Trig", 182, "D23", None, 905), ("Echo", 212, "D22", DV, 905)], pwr="5"),
    "f1": dict(lado="R", y0=245, h=80, t="YF-S401 · F1", s="caída de T3 (después de P2)", k="flu",
               pines=[("Señal", 300, "D21", DV, 905)], pwr="5"),
    "lv3": dict(lado="R", y0=340, h=100, t="HC-SR04 · T3 Filtered", s="nivel", k="niv",
                pines=[("Trig", 392, "D19", None, 915), ("Echo", 422, "D18", DV, 890)], pwr="5"),
    "lv1": dict(lado="R", y0=460, h=100, t="HC-SR04 · T1 Service", s="nivel", k="niv",
                pines=[("Trig", 512, "TX2 · 17", None, 915), ("Echo", 542, "RX2 · 16", DV, 890)], pwr="5"),
    "f2": dict(lado="R", y0=575, h=80, t="YF-S401 · F2", s="caída de T1 (después de P3)", k="flu",
               pines=[("Señal", 630, "D4", DV, 875)], pwr="5"),
}
LX0, LX1 = 270, 470       # componentes de la izquierda
RX0, RX1 = 1050, 1250     # componentes de la derecha
DIV_L, DIV_R = 520, 990


def _gnd(x, y):
    return (f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y + 9}" class="w thin" style="stroke:{COL["gnd"]}"/>'
            f'<line x1="{x - 7}" y1="{y + 9}" x2="{x + 7}" y2="{y + 9}" class="gsym"/>'
            f'<line x1="{x - 4}" y1="{y + 13}" x2="{x + 4}" y2="{y + 13}" class="gsym"/>')


def esquema(ids, titulo_aria):
    s = []
    a = s.append
    usados = {}
    for cid in ids:
        c = COMP[cid]
        for (_, _, pin, *_) in c["pines"]:
            usados[pin] = "v5" if pin == "VIN" else ("gnd" if pin == "GND" else c["k"])
        if c["pwr"] == "3":
            usados["3V3"] = "v3"
    if any(COMP[c]["pwr"] for c in ids):
        usados.setdefault("GND", "gnd")
        if any(COMP[c]["pwr"] in ("5", "tip", "led") for c in ids) and "fuente" not in ids:
            usados["VIN"] = "v5"
    alto = max([BY + BH + 70] + [COMP[c]["y0"] + COMP[c]["h"] + 16 for c in ids])
    a(f'<svg viewBox="0 0 1300 {alto}" class="esq" role="img" aria-label="{titulo_aria}">')
    # placa
    a(f'<text x="{BX + BW / 2}" y="{BY - 34}" class="t-board" text-anchor="middle">ESP32 DevKit V1</text>')
    a(f'<text x="{BX + BW / 2}" y="{BY - 16}" class="t-small" text-anchor="middle">30 pines · vista de frente</text>')
    a(f'<rect x="{BX}" y="{BY}" width="{BW}" height="{BH}" rx="10" class="board"/>')
    a(f'<rect x="{BX + 55}" y="{BY + 200}" width="90" height="120" rx="4" class="chip"/>')
    a(f'<text x="{BX + 100}" y="{BY + 265}" class="t-chip" text-anchor="middle">ESP32</text>')
    a(f'<rect x="{BX + 75}" y="{BY + BH - 4}" width="50" height="22" rx="3" class="usb"/>')
    a(f'<text x="{BX + 100}" y="{BY + BH + 36}" class="t-small" text-anchor="middle">USB → computadora</text>')
    for lado, nombres, px, anc, tx in (("L", LEFT, BX, "start", BX + 14), ("R", RIGHT, BX + BW, "end", BX + BW - 14)):
        for i, n in enumerate(nombres):
            yy = py(i)
            k = usados.get(n)
            cls = f"pin p-{k}" if k else ("pin p-evit" if n in EVITAR else "pin")
            a(f'<circle cx="{px}" cy="{yy}" r="5" class="{cls}"/>')
            a(f'<text x="{tx}" y="{yy + 4}" text-anchor="{anc}" class="t-pin {cls}">{n}</text>')
    # componentes
    for cid in ids:
        c = COMP[cid]
        izq = c["lado"] == "L"
        x0, x1 = (LX0, LX1) if izq else (RX0, RX1)
        k = c["k"]
        a(f'<rect x="{x0}" y="{c["y0"]}" width="{x1 - x0}" height="{c["h"]}" rx="9" class="comp" style="fill:{TINT[k]};stroke:{COL[k]}"/>')
        tx, ta = (x0 + 12, "start") if izq else (x1 - 12, "end")
        a(f'<text x="{tx}" y="{c["y0"] + 22}" text-anchor="{ta}" class="t-comp">{c["t"]}</text>')
        a(f'<text x="{tx}" y="{c["y0"] + 39}" text-anchor="{ta}" class="t-small">{c["s"]}</text>')
        if c["pwr"]:
            yb = c["y0"] + c["h"] - 14
            ox, ox2, ta2 = (x0, x0 - 16, "end") if izq else (x1, x1 + 16, "start")
            tx2 = ox2 - 4 if izq else ox2 + 4
            arriba, abajo, txt = {
                "5": (("5V", "v5"), ("GND", "gnd"), "VCC · GND"),
                "3": (("3V3", "v3"), ("GND", "gnd"), "patas: 3V3 · GND"),
                "tip": (("+5V", "v5"), ("GND", "gnd"), "emisores a GND · bombas a +5 V"),
                "led": (("+5V", "v5"), ("GND", "gnd"), "220 Ω a +5 V · emisor a GND"),
            }[c["pwr"]]
            a(f'<text x="{tx}" y="{yb + 4}" text-anchor="{ta}" class="t-spin">{txt}</text>')
            a(f'<line x1="{ox}" y1="{yb - 5}" x2="{ox2}" y2="{yb - 5}" class="w" style="stroke:{COL[arriba[1]]}"/>')
            a(f'<line x1="{ox}" y1="{yb + 5}" x2="{ox2}" y2="{yb + 5}" class="w" style="stroke:{COL[abajo[1]]}"/>')
            a(f'<text x="{tx2}" y="{yb - 1}" text-anchor="{ta2}" class="t-tag" style="fill:{COL[arriba[1]]}">{arriba[0]}</text>')
            a(f'<text x="{tx2}" y="{yb + 12}" text-anchor="{ta2}" class="t-tag" style="fill:{COL[abajo[1]]}">{abajo[0]}</text>')
        for (nombre, yc, pin, caja, ln) in c["pines"]:
            kk = "v5" if pin == "VIN" else ("gnd" if pin == "GND" else k)
            col = COL[kk]
            if izq:
                yb = LY[pin]
                pts = [(x1, yc), (ln, yc), (ln, yb), (BX, yb)]
                sx, sa, ex, dx = x1 - 10, "end", x1, DIV_L
            else:
                yb = RY[pin]
                pts = [(BX + BW, yb), (ln, yb), (ln, yc), (x0, yc)]
                sx, sa, ex, dx = x0 + 10, "start", x0, DIV_R
            if yc == yb:
                pts = [pts[0], pts[-1]]
            d = "M" + " L".join(f"{x},{y}" for x, y in pts)
            a(f'<path d="{d}" class="w" style="stroke:{col}"/>')
            a(f'<circle cx="{ex}" cy="{yc}" r="4" style="fill:{col}"/>')
            a(f'<text x="{sx}" y="{yc + 4}" text-anchor="{sa}" class="t-spin">{nombre}</text>')
            if caja:
                g = _gnd(dx, yc + 11) if caja == DV else ""
                a(f'<g>{g}<rect x="{dx - 30}" y="{yc - 11}" width="60" height="22" rx="5" class="divbox" style="stroke:{col}"/>'
                  f'<text x="{dx}" y="{yc + 4}" text-anchor="middle" class="t-div">{caja}</text></g>')
    a("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ bombas con TIP120 (una, igual para las 3)
def _res(x, y, alto, etiqueta, valor, horizontal=False):
    """Resistencia en zigzag. Vertical desde (x,y) hacia abajo, u horizontal hacia la derecha."""
    if horizontal:
        n = alto / 6
        d = f"M{x},{y} l{n / 2},-7 l{n},14 l{n},-14 l{n},14 l{n},-14 l{n / 2},7"
        return (f'<path d="{d}" class="zig"/><text x="{x + alto / 2}" y="{y - 13}" text-anchor="middle" class="t-comp">{etiqueta}</text>'
                f'<text x="{x + alto / 2}" y="{y + 24}" text-anchor="middle" class="t-small">{valor}</text>')
    n = alto / 6
    d = f"M{x},{y} l7,{n / 2} l-14,{n} l14,{n} l-14,{n} l14,{n} l-7,{n / 2}"
    return (f'<path d="{d}" class="zig"/><text x="{x + 14}" y="{y + alto / 2}" class="t-comp">{etiqueta}</text>'
            f'<text x="{x + 14}" y="{y + alto / 2 + 15}" class="t-small">{valor}</text>')


def _tip_svg():
    R, G, T = COL["v5"], COL["gnd"], COL["tip"]
    return f'''<svg viewBox="0 0 900 400" class="esq2" role="img" aria-label="Circuito de una bomba con TIP120">
<rect x="20" y="30" width="860" height="12" rx="4" style="fill:{TINT['v5']};stroke:{R}"/><text x="28" y="24" class="t-tag" style="fill:{R}">RIEL +5 V (adaptador)</text>
<rect x="20" y="360" width="860" height="12" rx="4" style="fill:{TINT['gnd']};stroke:{G}"/><text x="28" y="392" class="t-tag" style="fill:{G}">RIEL GND (común con el GND del ESP32)</text>
<rect x="30" y="180" width="90" height="44" rx="8" class="board"/><text x="75" y="207" text-anchor="middle" class="t-chip" style="font-size:13px">GPIO25</text>
<text x="75" y="242" text-anchor="middle" class="t-small">P2 → D26 · P3 → D27</text>
<line x1="120" y1="202" x2="170" y2="202" class="w" style="stroke:{T}"/>
{_res(170, 202, 90, "R1", "1 kΩ", True)}
<line x1="260" y1="202" x2="380" y2="202" class="w" style="stroke:{T}"/>
<circle cx="320" cy="202" r="4" style="fill:{T}"/>
<line x1="320" y1="202" x2="320" y2="240" class="w" style="stroke:{T}"/>
{_res(320, 240, 80, "R2", "10 kΩ · baja a GND")}
<line x1="320" y1="320" x2="320" y2="360" class="w" style="stroke:{G}"/>
<circle cx="420" cy="202" r="48" style="fill:#fff;stroke:{T};stroke-width:1.8"/>
<line x1="380" y1="202" x2="402" y2="202" class="w" style="stroke:{T}"/>
<line x1="402" y1="176" x2="402" y2="228" style="stroke:{G};stroke-width:3"/>
<line x1="402" y1="190" x2="440" y2="166" class="w" style="stroke:{G}"/><line x1="402" y1="214" x2="440" y2="238" class="w" style="stroke:{G}"/>
<path d="M432,230 l10,10 l-13,1 z" style="fill:{G}"/>
<text x="420" y="268" text-anchor="middle" class="t-comp">TIP120</text>
<text x="368" y="194" class="t-tag" style="fill:{T}">B</text><text x="446" y="160" class="t-tag">C</text><text x="446" y="252" class="t-tag">E</text>
<line x1="440" y1="166" x2="440" y2="130" class="w" style="stroke:{G}"/><line x1="440" y1="238" x2="440" y2="360" class="w" style="stroke:{G}"/>
<line x1="440" y1="130" x2="600" y2="130" class="w" style="stroke:{G}"/>
<circle cx="600" cy="130" r="4" style="fill:{G}"/><circle cx="600" cy="42" r="4" style="fill:{R}"/>
<line x1="600" y1="42" x2="600" y2="66" class="w" style="stroke:{R}"/>
<circle cx="600" cy="98" r="30" style="fill:#fff;stroke:#2961B1;stroke-width:1.8"/><text x="600" y="103" text-anchor="middle" class="t-comp">P1</text>
<line x1="600" y1="128" x2="600" y2="130" class="w" style="stroke:{G}"/>
<text x="610" y="62" class="t-tag" style="fill:{R}">rojo +</text><text x="610" y="146" class="t-tag" style="fill:{G}">negro −</text>
<line x1="600" y1="56" x2="700" y2="56" class="w thin" style="stroke:{R}"/><line x1="600" y1="130" x2="700" y2="130" class="w thin" style="stroke:{G}"/>
<line x1="700" y1="56" x2="700" y2="80" class="w thin" style="stroke:{R}"/><line x1="700" y1="106" x2="700" y2="130" class="w thin" style="stroke:{G}"/>
<path d="M688,106 l12,-24 l12,24 z" style="fill:#fff;stroke:{G};stroke-width:1.6"/><line x1="686" y1="81" x2="714" y2="81" style="stroke:{G};stroke-width:3"/>
<text x="722" y="88" class="t-comp">D1 · 1N4007</text><text x="722" y="104" class="t-small">franja (cátodo) hacia +5 V</text>
<text x="560" y="200" class="t-small">El TIP120 es un interruptor en el cable</text>
<text x="560" y="216" class="t-small">negro de la bomba. El GPIO solo le da</text>
<text x="560" y="232" class="t-small">una corriente chiquita a la base; la</text>
<text x="560" y="248" class="t-small">corriente de la bomba sale del adaptador.</text>
<text x="560" y="276" class="t-small" style="fill:{T}">El TIP120 pierde ≈ 1 V: la bomba</text>
<text x="560" y="292" class="t-small" style="fill:{T}">recibe ≈ 4 V. R2 evita que arranque</text>
<text x="560" y="308" class="t-small" style="fill:{T}">sola al encender el ESP32.</text>
<g transform="translate(800,190)">
<rect x="0" y="0" width="70" height="56" rx="4" style="fill:#3A4556"/><circle cx="35" cy="14" r="7" style="fill:#A3967B"/>
<text x="35" y="44" text-anchor="middle" class="t-tag" style="fill:#fff">TIP120</text>
<line x1="14" y1="56" x2="14" y2="96" style="stroke:#A3967B;stroke-width:4"/><line x1="35" y1="56" x2="35" y2="96" style="stroke:#A3967B;stroke-width:4"/><line x1="56" y1="56" x2="56" y2="96" style="stroke:#A3967B;stroke-width:4"/>
<text x="14" y="112" text-anchor="middle" class="t-tag" style="fill:{T}">B</text><text x="35" y="112" text-anchor="middle" class="t-tag">C</text><text x="56" y="112" text-anchor="middle" class="t-tag">E</text>
<text x="35" y="-8" text-anchor="middle" class="t-small">letras hacia ti</text>
</g>
</svg>'''


TIP_SVG = _tip_svg()


# ------------------------------------------------------------------ LEDs de las llaves (un pin)
def _led(x, y, color, nombre):
    """LED vertical: ánodo arriba (x,y), cátodo abajo (x,y+22)."""
    return (f'<path d="M{x - 12},{y} l24,0 l-12,20 z" style="fill:{color};stroke:{color}"/>'
            f'<line x1="{x - 12}" y1="{y + 20}" x2="{x + 12}" y2="{y + 20}" style="stroke:{color};stroke-width:2.6"/>'
            f'<text x="{x}" y="{y + 11}" text-anchor="middle" class="t-tag" style="fill:#fff;font-size:9px">{nombre}</text>')


def _leds_svg():
    R, G, L = COL["v5"], COL["gnd"], COL["led"]
    AZ, VE = "#2961B1", "#5B8A1A"
    s = [f'<svg viewBox="0 0 1060 500" class="esq2" role="img" aria-label="Circuito de los LEDs de las llaves con un solo pin">',
         f'<rect x="20" y="30" width="1020" height="12" rx="4" style="fill:{TINT["v5"]};stroke:{R}"/><text x="28" y="24" class="t-tag" style="fill:{R}">RIEL +5 V</text>',
         f'<rect x="20" y="430" width="1020" height="12" rx="4" style="fill:{TINT["gnd"]};stroke:{G}"/><text x="28" y="462" class="t-tag" style="fill:{G}">RIEL GND</text>']
    llaves = [("Fregadero", False), ("Lavabo", False), ("Ducha", False), ("Inodoro", True), ("Jardín", True), ("Lavado", True)]
    xs = [130, 230, 330, 470, 620, 770]
    for (nom, lluvia), x in zip(llaves, xs):
        s.append(f'<circle cx="{x}" cy="42" r="3.5" style="fill:{R}"/><line x1="{x}" y1="42" x2="{x}" y2="70" class="w" style="stroke:{R}"/>')
        s.append(_res(x, 70, 70, "", "220 Ω"))
        s.append(f'<text x="{x}" y="478" text-anchor="middle" class="t-comp">{nom}</text>'
                 f'<text x="{x}" y="494" text-anchor="middle" class="t-small">{"azul / verde" if lluvia else "siempre azul"}</text>')
        if not lluvia:
            s.append(f'<line x1="{x}" y1="140" x2="{x}" y2="180" class="w" style="stroke:{L}"/>')
            s.append(_led(x, 180, AZ, "A"))
            s.append(f'<line x1="{x}" y1="200" x2="{x}" y2="430" class="w thin" style="stroke:{G}"/>')
        else:
            s.append(f'<line x1="{x}" y1="140" x2="{x}" y2="160" class="w" style="stroke:{L}"/>')
            s.append(f'<circle cx="{x}" cy="160" r="4" style="fill:{L}"/><line x1="{x - 30}" y1="160" x2="{x + 30}" y2="160" class="w" style="stroke:{L}"/>')
            s.append(f'<line x1="{x - 30}" y1="160" x2="{x - 30}" y2="180" class="w" style="stroke:{L}"/>')
            s.append(f'<line x1="{x + 30}" y1="160" x2="{x + 30}" y2="180" class="w" style="stroke:{L}"/>')
            s.append(_led(x - 30, 180, AZ, "A"))
            s.append(_led(x + 30, 180, VE, "V"))
            s.append(f'<line x1="{x - 30}" y1="200" x2="{x - 30}" y2="430" class="w thin" style="stroke:{G}"/>')
            s.append(f'<line x1="{x + 30}" y1="200" x2="{x + 30}" y2="290" class="w" style="stroke:{VE}"/>')
            s.append(f'<circle cx="{x + 30}" cy="290" r="4" style="fill:{VE}"/>')
    s.append(f'<line x1="500" y1="290" x2="880" y2="290" class="w" style="stroke:{VE}"/>')
    s.append(f'<text x="820" y="280" class="t-small">cátodos de los 3 verdes</text>')
    s.append(f'<line x1="880" y1="290" x2="880" y2="318" class="w" style="stroke:{VE}"/>')
    # NPN (dibujado con la base a la derecha)
    s.append(f'<circle cx="892" cy="350" r="30" style="fill:#fff;stroke:{L};stroke-width:1.8"/>')
    s.append(f'<line x1="904" y1="332" x2="904" y2="368" style="stroke:{G};stroke-width:3"/>')
    s.append(f'<line x1="904" y1="340" x2="880" y2="322" class="w" style="stroke:{G}"/><line x1="904" y1="360" x2="880" y2="378" class="w" style="stroke:{G}"/>')
    s.append(f'<path d="M884,368 l-6,11 l12,-1 z" style="fill:{G}"/>')
    s.append(f'<line x1="880" y1="318" x2="880" y2="322" class="w" style="stroke:{G}"/><line x1="880" y1="378" x2="880" y2="430" class="w" style="stroke:{G}"/>')
    s.append(f'<text x="868" y="318" text-anchor="end" class="t-tag">C</text><text x="868" y="392" text-anchor="end" class="t-tag">E</text><text x="912" y="344" class="t-tag" style="fill:{L}">B</text>')
    s.append(f'<text x="810" y="346" text-anchor="end" class="t-comp">NPN chico</text><text x="810" y="362" text-anchor="end" class="t-small">2N2222 · BC547 · 2N3904</text>')
    s.append(f'<line x1="904" y1="350" x2="920" y2="350" class="w" style="stroke:{L}"/>')
    s.append(_res(920, 350, 60, "", "1 kΩ", True))
    s.append(f'<line x1="980" y1="350" x2="985" y2="350" class="w" style="stroke:{L}"/>')
    s.append(f'<rect x="985" y="330" width="66" height="40" rx="8" class="board"/><text x="1018" y="355" text-anchor="middle" class="t-chip" style="font-size:12px">GPIO13</text>')
    s.append('</svg>')
    return "".join(s)


LEDS_SVG = _leds_svg()

# ------------------------------------------------------------------ llave táctil y potenciómetro (detalles chicos)
TOQUE_SVG = f'''<svg viewBox="0 0 380 220" class="det" role="img" aria-label="Conexión del interruptor de la llave">
<rect x="20" y="60" width="80" height="40" rx="8" class="board"/><text x="60" y="85" text-anchor="middle" class="t-chip" style="font-size:13px">GPIO33</text>
<rect x="20" y="130" width="80" height="40" rx="8" style="fill:{TINT['gnd']};stroke:{COL['gnd']}"/><text x="60" y="155" text-anchor="middle" class="t-comp">GND</text>
<path d="M100,80 C150,80 170,96 222,96" class="w" style="stroke:{COL['tac']}"/>
<path d="M100,150 C150,150 170,124 222,124" class="w" style="stroke:{COL['gnd']}"/>
<rect x="222" y="70" width="96" height="80" rx="8" style="fill:{TINT['tac']};stroke:{COL['tac']};stroke-width:1.6"/>
<circle cx="250" cy="96" r="5" style="fill:{COL['tac']}"/><circle cx="250" cy="124" r="5" style="fill:{COL['gnd']}"/>
<circle cx="290" cy="96" r="4" style="fill:#fff;stroke:#8A939E"/><circle cx="290" cy="124" r="4" style="fill:#fff;stroke:#8A939E"/>
<text x="270" y="64" text-anchor="middle" class="t-small">interruptor 8.5 mm</text>
<text x="262" y="96" class="t-small" style="font-size:10px">centro</text><text x="262" y="124" class="t-small" style="font-size:10px">orilla</text>
<text x="20" y="196" class="t-small">Sin resistencia: el ESP32 usa su pull-up interno (INPUT_PULLUP).</text>
<text x="20" y="212" class="t-small">Hundido = LOW · suelto = HIGH. Cada cambio abre o cierra la llave.</text>
</svg>'''

POT_DET_SVG = f'''<svg viewBox="0 0 380 220" class="det" role="img" aria-label="Conexión del potenciómetro">
<circle cx="190" cy="80" r="44" style="fill:#fff;stroke:{COL['v3']};stroke-width:1.8"/>
<line x1="190" y1="80" x2="214" y2="50" style="stroke:{COL['v3']};stroke-width:3"/><text x="190" y="150" text-anchor="middle" class="t-comp">10 kΩ</text>
<line x1="150" y1="118" x2="150" y2="160" class="w" style="stroke:{COL['v3']}"/><line x1="190" y1="124" x2="190" y2="160" class="w" style="stroke:{COL['cal']}"/>
<line x1="230" y1="118" x2="230" y2="160" class="w" style="stroke:{COL['gnd']}"/>
<text x="150" y="178" text-anchor="middle" class="t-tag" style="fill:{COL['v3']}">3V3</text>
<text x="190" y="194" text-anchor="middle" class="t-tag" style="fill:{COL['cal']}">T3 → VP · 36 · T1 → VN · 39</text>
<text x="230" y="178" text-anchor="middle" class="t-tag">GND</text>
<text x="20" y="20" class="t-small">Uno por tanque, los dos iguales.</text>
<text x="20" y="214" class="t-small" style="fill:{COL['v3']}">Al pin 3V3 del ESP32, NUNCA a 5 V. Sin divisor.</text>
</svg>'''

DIV_SVG = f'''<svg viewBox="0 0 360 250" class="det" role="img" aria-label="Divisor de voltaje 10k/20k">
<text x="20" y="30" class="t-comp">Salida del sensor (hasta 5 V)</text>
<line x1="80" y1="40" x2="80" y2="62" class="w" style="stroke:#2961B1"/>
<path d="M80,62 l10,6 l-20,12 l20,12 l-20,12 l20,12 l-10,6" class="zig"/>
<text x="104" y="96" class="t-comp">R1</text><text x="132" y="96" class="t-small">10 kΩ</text>
<line x1="80" y1="122" x2="80" y2="140" class="w" style="stroke:#2961B1"/>
<circle cx="80" cy="140" r="5" style="fill:#2961B1"/>
<line x1="80" y1="140" x2="250" y2="140" class="w" style="stroke:#2961B1"/>
<text x="258" y="136" class="t-comp">ESP32</text><text x="258" y="152" class="t-comp">pin</text>
<text x="160" y="132" class="t-small" text-anchor="middle">≈ 3.3 V máx</text>
<line x1="80" y1="140" x2="80" y2="158" class="w" style="stroke:#2961B1"/>
<path d="M80,158 l10,6 l-20,12 l20,12 l-20,12 l20,12 l-10,6" class="zig"/>
<text x="104" y="192" class="t-comp">R2</text><text x="132" y="192" class="t-small">20 kΩ</text>
<line x1="80" y1="218" x2="80" y2="230" class="w" style="stroke:#1F2A3A"/>
<line x1="66" y1="230" x2="94" y2="230" class="gsym"/><line x1="71" y1="236" x2="89" y2="236" class="gsym"/><line x1="76" y1="242" x2="84" y2="242" class="gsym"/>
<text x="104" y="240" class="t-small">GND</text>
</svg>'''


# ------------------------------------------------------------------ plomería: tanques, bombas, flujo, espacio de aire
def _tanque(x, y, nombre, sub, nivel, color):
    w, h = 130, 150
    yl = y + h * (1 - nivel)
    return (f'<rect x="{x}" y="{yl}" width="{w}" height="{y + h - yl}" style="fill:{color};opacity:.35"/>'
            f'<path d="M{x},{y} L{x},{y + h} L{x + w},{y + h} L{x + w},{y}" style="fill:none;stroke:#1F2A3A;stroke-width:2"/>'
            f'<text x="{x + w / 2}" y="{y + h + 20}" text-anchor="middle" class="t-comp">{nombre}</text>'
            f'<text x="{x + w / 2}" y="{y + h + 36}" text-anchor="middle" class="t-small">{sub}</text>')


def _bomba(x, y, n):
    return (f'<circle cx="{x}" cy="{y}" r="14" style="fill:#fff;stroke:{COL["tip"]};stroke-width:1.8"/>'
            f'<text x="{x}" y="{y + 4}" text-anchor="middle" class="t-tag" style="fill:{COL["tip"]}">{n}</text>')


def _flujo(x, y, n):
    return (f'<rect x="{x - 20}" y="{y - 11}" width="40" height="22" rx="5" style="fill:{TINT["flu"]};stroke:{COL["flu"]};stroke-width:1.6"/>'
            f'<text x="{x}" y="{y + 4}" text-anchor="middle" class="t-tag" style="fill:{COL["flu"]}">{n}</text>')


def _hidra_svg():
    AZ, LL, VE = "#2961B1", "#5B8AC9", "#5B8A1A"
    H = "w hose"
    return f'''<svg viewBox="0 0 1000 540" class="esq2" role="img" aria-label="Plomería: tanques, bombas, sensores de flujo y espacio de aire">
<path d="M40,70 L140,30 L240,70" style="fill:none;stroke:#7A6142;stroke-width:3"/><text x="140" y="22" text-anchor="middle" class="t-small">techo (lluvia)</text>
<path d="M200,70 L200,120" class="{H}" style="stroke:{LL}"/>
{_tanque(140, 120, "T2 · Rain", "lluvia del techo", .55, LL)}
{_bomba(175, 250, "P1")}
<path d="M175,236 L175,90 L330,90 L330,100" class="{H}" style="stroke:{LL}"/>
<rect x="300" y="100" width="60" height="50" rx="6" style="fill:#F3EDE3;stroke:#7A6142;stroke-width:1.6"/><text x="330" y="129" text-anchor="middle" class="t-tag" style="fill:#7A6142">FILTRO</text>
<path d="M330,150 L330,160 L400,160 L400,186" class="{H}" style="stroke:{VE}"/>
{_tanque(380, 170, "T3 · Filtered", "pH · turbidez SIM", .7, VE)}
{_bomba(480, 300, "P2")}
<path d="M480,286 L480,80 L640,80 L640,150" class="{H}" style="stroke:{VE}"/>
{_flujo(640, 140, "F1")}
<path d="M640,151 L640,196" class="{H}" style="stroke:{VE}"/>
<circle cx="560" cy="80" r="4.5" style="fill:#fff;stroke:{VE};stroke-width:2"/>
<text x="580" y="104" text-anchor="middle" class="t-small" style="font-size:10px">agujeritos antisifón</text>
{_tanque(20, 340, "T1 · Service", "red + flotador · pH · turbidez SIM", .8, AZ)}
<path d="M6,380 L20,380" class="{H}" style="stroke:{AZ}"/><text x="6" y="372" class="t-small" style="font-size:10px">red</text>
{_bomba(55, 470, "P3")}
<path d="M55,456 L55,322 L285,322 L285,60 L700,60 L700,150" class="{H}" style="stroke:{AZ}"/>
{_flujo(700, 140, "F2")}
<path d="M700,151 L700,196" class="{H}" style="stroke:{AZ}"/>
<circle cx="600" cy="60" r="4.5" style="fill:#fff;stroke:{AZ};stroke-width:2"/>
<line x1="610" y1="196" x2="730" y2="196" style="stroke:#7A6142;stroke-width:5;stroke-linecap:round"/><text x="740" y="200" class="t-small">soporte + cinchos</text>
<path d="M640,196 L640,214" style="stroke:{VE};stroke-width:6"/><path d="M700,196 L700,214" style="stroke:{AZ};stroke-width:6"/>
<text x="616" y="232" text-anchor="end" class="t-small">tubos rígidos</text>
<line x1="745" y1="214" x2="745" y2="238" style="stroke:#857C6A"/><line x1="740" y1="214" x2="750" y2="214" style="stroke:#857C6A"/><line x1="740" y1="238" x2="750" y2="238" style="stroke:#857C6A"/>
<text x="756" y="230" class="t-tag" style="fill:{COL['tip']}">≈ 2 cm de aire</text>
<path d="M600,238 L740,238 L686,290 L686,330 L654,330 L654,290 Z" style="fill:#fff;stroke:#1F2A3A;stroke-width:2"/>
<text x="670" y="256" text-anchor="middle" class="t-small">embudo</text>
<path d="M670,330 L670,380" class="{H}" style="stroke:#1F2A3A"/>
<rect x="620" y="380" width="100" height="44" rx="8" style="fill:{TINT['tac']};stroke:{COL['tac']};stroke-width:1.6"/>
<text x="670" y="400" text-anchor="middle" class="t-comp">Llave jardín</text><text x="670" y="416" text-anchor="middle" class="t-small">interruptor · REAL</text>
<text x="780" y="300" class="t-small">Los tubos nunca tocan el agua</text>
<text x="780" y="316" class="t-small">del embudo: el agua no puede</text>
<text x="780" y="332" class="t-small">regresar por la bomba apagada</text>
<text x="780" y="348" class="t-small">ni mezclar lluvia con servicio.</text>
<text x="780" y="376" class="t-small" style="fill:{VE}">verde = ruta de lluvia filtrada (P2)</text>
<text x="780" y="392" class="t-small" style="fill:{AZ}">azul = ruta de servicio (P3)</text>
</svg>'''


HIDRA_SVG = _hidra_svg()

CSS = """
:root{--brand:#2961B1;--ink:#1F2A3A;--ink2:#4B5160;--mut:#857C6A;--line:#E3DACA;--line2:#F0EBE0;--pg:#FAF7F0;--warn-s:#FDF2DC;--ok-s:#EEF3CC;--bad-s:#FCE6E6;--lime:#C7D42B}
*{box-sizing:border-box}
body{margin:0;background:var(--pg);color:var(--ink);font:15px/1.55 "Segoe UI",Inter,system-ui,-apple-system,Arial,sans-serif}
.wrap{max-width:1200px;margin:0 auto;padding:28px 16px 64px;display:grid;gap:30px}
.k{font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--brand);font-weight:700}
h1{font-size:clamp(26px,4vw,34px);line-height:1.15;margin:4px 0 6px}
h2{font-size:20px;margin:0 0 12px}
h3{font-size:15px;margin:0 0 6px}
p{margin:0 0 10px;max-width:80ch}
.lead{color:var(--ink2);font-size:16px}
.panel{background:#fff;border:1px solid var(--line);border-radius:14px;padding:18px 20px}
.scroll{overflow-x:auto}
.esq{display:block;width:100%;min-width:900px;height:auto}
.esq2{display:block;width:100%;min-width:760px;height:auto}
.det{display:block;width:100%;max-width:380px}
.board{fill:#1F2A3A}.chip{fill:#3A4556}.usb{fill:#A3967B}
.comp{stroke-width:1.6}
.pin{fill:#fff;stroke:#A3967B;stroke-width:1.5}
.pin.p-niv{fill:#2961B1;stroke:#2961B1}.pin.p-cal{fill:#7A6142;stroke:#7A6142}.pin.p-flu{fill:#5B8A1A;stroke:#5B8A1A}
.pin.p-tip{fill:#B07300;stroke:#B07300}.pin.p-tac{fill:#7B4FB0;stroke:#7B4FB0}.pin.p-led{fill:#0E8A7E;stroke:#0E8A7E}
.pin.p-v5{fill:#D23F3F;stroke:#D23F3F}.pin.p-v3{fill:#E07B00;stroke:#E07B00}.pin.p-gnd{fill:#1F2A3A;stroke:#fff}
.pin.p-evit{fill:#3A4556;stroke:#6B7380}
.t-pin{font:11.5px ui-monospace,Consolas,monospace;fill:#C9CED6}
.t-pin.p-niv,.t-pin.p-cal,.t-pin.p-flu,.t-pin.p-tip,.t-pin.p-tac,.t-pin.p-led,.t-pin.p-v5,.t-pin.p-v3,.t-pin.p-gnd{fill:#fff;font-weight:700}
.t-pin.p-evit{fill:#6B7380}
.t-board{font:700 16px "Segoe UI",Arial;fill:var(--ink)}
.t-chip{font:700 15px "Segoe UI",Arial;fill:#C9CED6}
.t-comp{font:700 13px "Segoe UI",Arial;fill:var(--ink)}
.t-small{font:11.5px "Segoe UI",Arial;fill:var(--mut)}
.t-spin{font:11.5px ui-monospace,Consolas,monospace;fill:var(--ink2)}
.t-tag{font:700 10.5px "Segoe UI",Arial;fill:var(--ink)}
.t-div{font:700 10.5px ui-monospace,Consolas,monospace;fill:var(--ink)}
.w{fill:none;stroke-width:2.2;stroke-linejoin:round;stroke-linecap:round}.w.thin{stroke-width:1.4}.w.hose{stroke-width:5;opacity:.8}
.divbox{fill:#fff;stroke-width:1.5}
.gsym{stroke:#1F2A3A;stroke-width:1.4}
.zig{fill:none;stroke:#7A6142;stroke-width:2}
.leg{display:flex;flex-wrap:wrap;gap:8px 18px;font-size:13px;margin-top:10px;color:var(--ink2)}
.leg span{display:inline-flex;align-items:center;gap:6px}.leg i{width:18px;height:4px;border-radius:2px;display:inline-block}
table{border-collapse:collapse;width:100%;font-size:14px}
th{text-align:left;font-size:11.5px;letter-spacing:.08em;text-transform:uppercase;color:var(--mut);padding:6px 8px;border-bottom:1px solid var(--line)}
td{padding:7px 8px;border-bottom:1px solid var(--line2);vertical-align:top}
code,.pc{font:13px ui-monospace,Consolas,monospace}
.pc{display:inline-block;padding:1px 7px;border-radius:6px;color:#fff;font-weight:700;font-size:12px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:20px}
.warn{background:var(--warn-s);border-radius:10px;padding:12px 14px;color:#6E4A00}
.ok{background:var(--ok-s);border-radius:10px;padding:12px 14px}
ol,ul{margin:0;padding-left:22px;display:grid;gap:6px;max-width:85ch}
pre{margin:0;padding:14px 16px;overflow-x:auto;font:12.5px/1.6 ui-monospace,Consolas,monospace;background:#1F2A3A;color:#E6EFFA;border-radius:10px}
a{color:var(--brand)}
.pasos a{font-weight:600}
.nav{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:14px}
@media (max-width:760px){.grid2{grid-template-columns:1fr}.panel{padding:14px}}
@media print{.scroll{overflow:visible}.esq,.esq2{min-width:0}section{break-inside:avoid}}
"""

LEYENDA = "".join(f'<span><i style="background:{COL[k]}"></i>{t}</span>' for k, t in
                  [("niv", "Nivel HC-SR04"), ("cal", "pH / turbidez"), ("v3", "Potenciómetro (3.3 V)"), ("flu", "Flujo YF-S401"),
                   ("tip", "Bombas TIP120"), ("tac", "Llave (interruptor)"), ("led", "LEDs"), ("v5", "+5 V"), ("gnd", "GND")]) + \
    '<span><i style="background:#3A4556"></i>Pines a evitar (arranque / USB)</span>'


def pc(pin, k):
    return f'<span class="pc" style="background:{COL[k]}">{pin}</span>'


FILAS = {
    "lv1": [("HC-SR04 · T1 Service", "Trig", pc("GPIO17 (TX2)", "niv"), "—"), ("", "Echo", pc("GPIO16 (RX2)", "niv"), "10k / 20k")],
    "lv2": [("HC-SR04 · T2 Rain", "Trig", pc("GPIO23", "niv"), "—"), ("", "Echo", pc("GPIO22", "niv"), "10k / 20k")],
    "lv3": [("HC-SR04 · T3 Filtered", "Trig", pc("GPIO19", "niv"), "—"), ("", "Echo", pc("GPIO18", "niv"), "10k / 20k")],
    "ph3": [("PH-4502C · pH T3", "Po", pc("GPIO34", "cal"), "10k / 20k")],
    "ph1": [("PH-4502C · pH T1", "Po", pc("GPIO35", "cal"), "10k / 20k")],
    "pot3": [("Potenciómetro 10 kΩ · turbidez T3 (simulada)", "centro", pc("GPIO36 (VP)", "v3"), "— (va a 3.3 V)"),
             ("", "extremos", pc("3V3", "v3") + " " + pc("GND", "gnd"), "—")],
    "pot": [("Potenciómetro 10 kΩ · turbidez T1 (simulada)", "centro", pc("GPIO39 (VN)", "v3"), "— (va a 3.3 V)"),
            ("", "extremos", pc("3V3", "v3") + " " + pc("GND", "gnd"), "—")],
    "f1": [("YF-S401 · F1 caída de T3 (P2)", "Amarillo (señal)", pc("GPIO21", "flu"), "10k / 20k")],
    "f2": [("YF-S401 · F2 caída de T1 (P3)", "Amarillo (señal)", pc("GPIO4", "flu"), "10k / 20k")],
    "touch": [("Interruptor de la llave del jardín", "centro de una fila", pc("GPIO33", "tac"), "— (pull-up interno)"),
              ("", "orilla de la misma fila", pc("GND", "gnd"), "—")],
    "tip": [("TIP120 Q1 → P1", "Base", pc("GPIO25", "tip"), "1 kΩ + 10 kΩ a GND"), ("TIP120 Q2 → P2", "Base", pc("GPIO26", "tip"), "1 kΩ + 10 kΩ a GND"),
            ("TIP120 Q3 → P3", "Base", pc("GPIO27", "tip"), "1 kΩ + 10 kΩ a GND"),
            ("", "Emisor · Colector", pc("GND", "gnd") + " · negro (−) de la bomba", "—"),
            ("Cada bomba", "rojo (+)", pc("riel +5 V", "v5"), "1N4007, franja a +5 V")],
    "leds": [("NPN chico (2N2222 / BC547)", "Base", pc("GPIO13", "led"), "1 kΩ"), ("", "Emisor · Colector", pc("GND", "gnd") + " · cátodos de los 3 verdes", "—"),
             ("6 resistencias", "lado de arriba", pc("riel +5 V", "v5"), "220 Ω c/u")],
}
PWR_FILA = [("Sensores de 5 V", "VCC / V+ / rojo", pc("riel +5 V", "v5"), "—"), ("", "GND / G / negro", pc("riel GND", "gnd"), "—")]


def tabla(ids, con_pwr=True):
    filas = [f for i in ids if i in FILAS for f in FILAS[i]] + (PWR_FILA if con_pwr else [])
    cuerpo = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in f) + "</tr>" for f in filas)
    return ('<div class="panel scroll"><table><thead><tr><th>Componente</th><th>Su pin</th><th>Va a</th>'
            f'<th>En el cable</th></tr></thead><tbody>{cuerpo}</tbody></table></div>')


def pagina(titulo, cuerpo):
    return (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{titulo}</title><style>{CSS}</style></head><body><div class="wrap">{cuerpo}</div></body></html>')


MATERIAL = [
    ("ESP32 DevKit V1 (30 pines) + cable USB de datos", "1", "—"),
    ("Adaptador 5 V 3 A con jack DC para protoboard", "1", "alimenta todo"),
    ("Protoboard grande + 1 mini (170 puntos) para los LEDs", "2", "—"),
    ("HC-SR04", "3", "nivel T1, T2, T3"),
    ("PH-4502C con sonda", "2", "pH T3 y T1"),
    ("Potenciómetro 10 kΩ", "2", "turbidez simulada T3 y T1"),
    ("YF-S401 flujo", "2", "F1 caída de T3 · F2 caída de T1"),
    ("Mini bomba sumergible 3–5 V", "3", "P1, P2, P3"),
    ("TIP120", "3", "una por bomba"),
    ("Diodo 1N4007", "3", "uno por bomba"),
    ("Transistor NPN chico 2N2222 / BC547 / 2N3904", "1", "LEDs"),
    ("LED azul 5 mm", "6", "las 6 llaves"),
    ("LED verde 5 mm", "3", "inodoro, jardín, lavado"),
    ("Resistencia 10 kΩ", "7 + 3 = 10", "7 divisores + 3 bajadas de base"),
    ("Resistencia 20 kΩ", "7", "divisores"),
    ("Resistencia 1 kΩ", "3 + 1 = 4", "bases de los TIP120 + NPN"),
    ("Resistencia 220 Ω", "6", "una por llave"),
    ("Capacitor electrolítico 470–1000 µF ≥ 10 V", "1", "entre +5 V y GND (recomendado)"),
    ("Interruptor de enclavamiento 8.5 mm (6 pines)", "1", "llave del jardín"),
    ("Manguera, 2 tubos rígidos cortos, embudo, soporte y cinchos", "—", "espacio de aire"),
    ("Filtro (arena / carbón) y 3 recipientes de 2.26 L", "—", "T1, T2, T3"),
]
TABLA_MAT = ('<div class="panel scroll"><table><thead><tr><th>Material</th><th>Cantidad</th><th>Para qué</th></tr></thead><tbody>'
             + "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in MATERIAL) + "</tbody></table></div>")

# ------------------------------------------------------------------ página general
TODOS = ["pot3", "pot", "ph3", "ph1", "touch", "tip", "leds", "fuente", "lv2", "f1", "lv3", "lv1", "f2"]
NAV = ('<nav class="nav"><a href="#esp32">ESP32</a><a href="#pines">Tabla de pines</a><a href="#bombas">Bombas</a>'
       '<a href="#leds">LEDs</a><a href="#toque">Llave y potenciómetros</a><a href="#plomeria">Plomería</a>'
       '<a href="#material">Material</a><a href="#orden">Orden de armado</a></nav>')
general = f'''
<header><div class="k">Tlaloc · hardware</div><h1>Conexiones de Tlaloc</h1>
<p class="lead">Todo lo físico de la maqueta: sensores, bombas con TIP120, llave del jardín (interruptor), LEDs de las llaves, 2 potenciómetros (turbidez simulada),
alimentación y plomería. Los pines son los mismos de <code>firmware/tlaloc/tlaloc.ino</code>. Arma y prueba un componente a la vez
con las guías de <code>pruebas/</code> (enlaces al final).</p>{NAV}</header>
<section id="esp32"><h2>ESP32 completo</h2><div class="panel scroll">{esquema(TODOS, "Diagrama completo de conexiones del ESP32")}</div><div class="leg">{LEYENDA}</div></section>
<section id="pines"><h2>Tabla de pines</h2>{tabla(["lv1", "lv2", "lv3", "ph3", "ph1", "pot3", "pot", "f1", "f2", "touch", "tip", "leds"])}</section>
<section class="grid2">
  <div class="panel"><h2>Alimentación</h2>
    <p>El adaptador de 5 V 3 A alimenta los rieles de la protoboard. De los rieles salen: <b>VIN</b> y <b>GND</b> del ESP32, el VCC/GND de cada sensor de 5 V, el <b>+</b> de las 3 bombas y las 6 resistencias de los LEDs.</p>
    <ul><li><b>Todas las tierras juntas</b> (adaptador, ESP32, sensores, emisores de los TIP120, NPN de los LEDs). Sin GND común nada funciona bien.</li>
    <li>Los 2 potenciómetros son lo único que va a <b>3V3</b> del ESP32 (no a 5 V).</li>
    <li>Pon el capacitor de 470–1000 µF entre +5 V y GND, cerca de los TIP120 (pata − a GND).</li>
    <li>Puedes programar por USB con el adaptador conectado.</li>
    <li>Las bombas nunca en seco: mételas al agua antes de probarlas.</li></ul>
  </div>
  <div class="panel"><h2>Por qué los divisores 10k / 20k</h2>
    <p>Los sensores trabajan a 5 V, pero un pin del ESP32 solo aguanta 3.3 V. El divisor baja la señal a dos tercios (5 V → 3.3 V) y el firmware multiplica por 1.5.</p>
    {DIV_SVG}
    <p style="margin-top:8px">Van en: los 3 Echo, los 2 Po de pH y las 2 señales de flujo (7 divisores). <b>No</b> van en Trig, en las bases de los transistores, en el interruptor de la llave ni en los potenciómetros.</p>
  </div>
</section>
<section id="bombas"><h2>Bombas con TIP120 (igual para las 3)</h2><div class="panel scroll">{TIP_SVG}</div>
<div class="panel" style="margin-top:12px"><ul>
<li>Q1 (GPIO25) mueve <b>P1</b> T2 → filtro → T3 · Q2 (GPIO26) mueve <b>P2</b> T3 → llave del jardín · Q3 (GPIO27) mueve <b>P3</b> T1 → llave del jardín.</li>
<li>TIP120 con las letras hacia ti y las patas abajo: <b>B · C · E</b> (izquierda a derecha). La placa metálica también es C: que no toque otra placa.</li>
<li>El diodo va <b>al revés</b> de lo que esperarías: la franja hacia +5 V. Protege al TIP120 cuando la bomba se apaga.</li>
<li>Si un TIP120 se calienta mucho, revisa el diodo y que la bomba no esté atorada.</li></ul></div></section>
<section id="leds"><h2>LEDs de las llaves (un solo pin)</h2><div class="panel scroll">{LEDS_SVG}</div>
<div class="panel" style="margin-top:12px"><ul>
<li><b>GPIO13 LOW</b>: el transistor está apagado y las 6 llaves se ven azules (ruta de servicio).</li>
<li><b>GPIO13 HIGH</b>: prenden los 3 verdes y su punto baja a ≈ 2.3 V; los azules de inodoro, jardín y lavado ya no alcanzan a prender. Las otras 3 siguen azules.</li>
<li>Usa un NPN chico, <b>no un TIP120</b>: el TIP120 deja ≈ 0.8 V y los azules se quedarían prendidos débilmente.</li>
<li>Los LEDs van en cada llave de la maqueta y llegan con cables a la mini protoboard; ahí quedan el NPN y las resistencias.</li>
<li>Pata larga del LED (ánodo) hacia la resistencia; pata corta (cátodo) a GND o al colector.</li>
<li>Patas del NPN con la cara plana hacia ti: 2N2222 y 2N3904 = <b>E · B · C</b>; BC547 = <b>C · B · E</b>. Revísalo antes de soldar.</li>
<li>Verde = la ruta actual es lluvia filtrada (el ESP32 lo decide con <code>tlaloc/tap/route</code>).</li></ul></div></section>
<section id="toque" class="grid2">
  <div class="panel"><h2>Llave del jardín (interruptor)</h2>{TOQUE_SVG}
    <p style="margin-top:8px">Cada cambio del interruptor (hundir o soltar) abre o cierra la llave; se cierra sola a los 3 min. Revísalo con la prueba 07.</p></div>
  <div class="panel"><h2>Potenciómetros (turbidez simulada T3 y T1)</h2>{POT_DET_SVG}
    <p style="margin-top:8px">Cada uno gira de 0 a 20 NTU. En la web salen con la etiqueta <b>SIMULATED</b>. El de T3 decide si el lote cumple (≤ 5 NTU) y si P2 se puede usar.</p></div>
</section>
<section id="plomeria"><h2>Plomería y espacio de aire</h2><div class="panel scroll">{HIDRA_SVG}</div>
<div class="panel" style="margin-top:12px"><ol>
<li>Cada manguera (P2 desde T3 y P3 desde T1) sube, pasa por su sensor de flujo en la <b>caída</b> (F1 en la de T3, F2 en la de T1, flecha hacia abajo) y termina en un tubo rígido corto (popote grueso o tubo de pluma).</li>
<li>Fija los dos tubos con cinchos a un soporte, apuntando hacia abajo y unos <b>2 cm arriba del borde</b> de un embudo chico. Que nunca toquen el agua.</li>
<li>El embudo baja directo a la salida de la llave del jardín.</li>
<li>Haz un agujerito (aguja caliente) en el punto más alto de cada manguera: rompe el sifón para que el tanque no se vacíe solo al apagar la bomba.</li>
<li>Sin válvulas check: no unas las dos mangueras con una T. Solo funcionaría con una check en cada rama.</li></ol></div></section>
<section id="material"><h2>Material completo</h2>{TABLA_MAT}</section>
<section id="orden" class="panel"><h2>Orden de armado</h2>
<ol class="pasos">
<li><a href="../pruebas/01_ultrasonicos/conexiones.html">01 · Nivel HC-SR04 ×3</a>: medir distancias y calibrar vacío/lleno.</li>
<li><a href="../pruebas/02_ph/conexiones.html">02 · pH PH-4502C ×2</a>: calibrar con buffers.</li>
<li><a href="../pruebas/03b_potenciometro/conexiones.html">03b · Potenciómetros (turbidez simulada T3 y T1)</a>: de 0 a 20 NTU.</li>
<li><a href="../pruebas/04_flujo/conexiones.html">04 · Flujo YF-S401 ×2</a>: pulsos por litro.</li>
<li><a href="../pruebas/05_rele_bombas/conexiones.html">05 · Bombas con TIP120</a>: primero con un LED, luego con las bombas sumergidas.</li>
<li><a href="../pruebas/06_wifi_mqtt/conexiones.html">06 · WiFi + MQTT</a>: el ESP32 habla con el servidor.</li>
<li><a href="../pruebas/07_llave_tactil/conexiones.html">07 · Llave del jardín</a>: revisar que el interruptor abre y cierra.</li>
<li><a href="../pruebas/08_leds/conexiones.html">08 · LEDs de las llaves</a>: azul / verde con un pin.</li>
<li>Copia las calibraciones a <code>firmware/tlaloc/tlaloc.ino</code>, pon en <code>true</code> las banderas <code>USAR_…</code> de lo que ya pasó su prueba, pon WiFi e IP del servidor, súbelo y abre <code>http://localhost:5050</code>.</li>
</ol></section>
<section class="warn"><b>Pines libres:</b> D33 y D14. Evita EN, TX0/RX0 (USB), D5, D2, D12 y D15: afectan el arranque o la subida del programa.</section>
'''
(RAIZ / "conexiones" / "conexiones_tlaloc.html").write_text(pagina("Tlaloc · Conexiones", general), encoding="utf-8")

# ------------------------------------------------------------------ páginas de las pruebas
SUBIR = """<li>Abre <code>{ino}</code> (en esta misma carpeta) con Arduino IDE.</li>
<li>Elige la placa <b>ESP32 Dev Module</b> y el puerto <b>COM</b> que aparece al conectar el ESP32 (COM3, COM5…). Si no aparece, instala el driver CP210x o CH340 y usa un cable USB de datos.</li>
<li>Dale a <b>Subir</b>. Si se queda en "Connecting…", mantén presionado el botón <b>BOOT</b> hasta que empiece a subir.</li>
<li>Cuando diga "Done uploading", abre el <b>Monitor Serie</b> a <b>115200 baudios</b>.</li>"""

PRUEBAS = [
    dict(c="01_ultrasonicos", n="01", t="Sensores de nivel HC-SR04 (×3)", ids=["lv2", "lv3", "lv1"],
         lead="Conecta solo los 3 HC-SR04. Revisa que cada uno mida bien la distancia y luego calibra vacío y lleno en cada tanque. No necesita WiFi.",
         mat="3 HC-SR04 · 3 resistencias de 10 kΩ · 3 de 20 kΩ · protoboard y jumpers · una regla",
         sal="""=== Prueba 01 · HC-SR04 ===
Tanque        distancia   agua      nivel    litros
T1 Service      13.5 cm    8.5 cm      50 %   1.13 L   (5/5 buenas)
T2 Rain         20.3 cm    1.7 cm      10 %   0.23 L   (5/5 buenas)
T3 Filtered   Echo pegado en HIGH  <- revisa el divisor: 10 kΩ del lado del sensor, 20 kΩ a GND""",
         probar=["Pon un libro a 10 cm de un sensor (mide con la regla). Debe marcar entre 9 y 11 cm. Repite a 20 cm.",
                 "Monta cada sensor en la tapa de su tanque, apuntando derecho hacia abajo.",
                 "Ya calibrado: vacío 22 cm, lleno 5 cm (2.26 L). Si cambian la altura del sensor: con los tanques vacíos escribe <b>v</b> en el Monitor Serie, llénalos hasta el 100 % y escribe <b>l</b>; la prueba imprime las líneas para copiar al firmware."],
         falla=["<b>\"sin lectura\":</b> VCC debe ir a 5 V (no a 3.3 V), Trig y Echo no deben estar al revés y el divisor del Echo debe estar bien armado.",
                "<b>Los números brincan:</b> el sensor está chueco o el recipiente es angosto y el sonido rebota en las paredes.",
                "<b>Marca 2–3 cm sin nada enfrente:</b> a menos de ~3 cm no mide. Sube el sensor."]),
    dict(c="02_ph", n="02", t="Sensores de pH PH-4502C (×2)", ids=["ph3", "ph1"],
         lead="Conecta solo los 2 módulos PH-4502C. Calibra cada sonda con soluciones buffer y copia los números al firmware.",
         mat="2 PH-4502C con sus sondas · 2 resistencias de 10 kΩ · 2 de 20 kΩ · buffers pH 7 y pH 4 · agua destilada",
         sal="""=== Prueba 02 · pH PH-4502C ===
Sonda          V pin    V sensor   pH
T3 Filtered   1.668 V   2.502 V     7.00
T1 Service    1.652 V   2.478 V     7.11""",
         probar=["Sonda en buffer pH 7. Espera 1–2 min a que el voltaje deje de moverse y anota <b>V sensor</b> → V7.",
                 "Enjuaga con agua destilada y seca con cuidado. Sonda en buffer pH 4, espera y anota → V4.",
                 "Pon V7 y V4 en la prueba y súbela otra vez: debe marcar ~7 y ~4. Después cópialos al firmware."],
         falla=["<b>\"muy alto\" (V pin > 3.15 V):</b> falta el divisor o está al revés. Nunca le llegues con 5 V al pin.",
                "<b>Casi 0 V:</b> Po desconectado o el módulo no tiene 5 V.",
                "<b>El pH se mueve por minutos:</b> es normal con sonda nueva. Mantenla húmeda; nunca dejes secar el bulbo."]),
    dict(c="03b_potenciometro", n="03b", t="Potenciómetros · turbidez simulada T3 y T1", ids=["pot3", "pot"], det=POT_DET_SVG,
         lead="No usamos sensor de turbidez real. Dos potenciómetros representan la turbidez de T3 (lluvia filtrada) y de T1 (servicio): de 0 a 20 NTU. En la web salen como SIMULATED.",
         mat="2 potenciómetros de 10 kΩ · 6 jumpers",
         sal="""=== Prueba 03b · Potenciómetros (turbidez simulada T3 y T1) ===
T3 0.53 V ·  3.2 NTU        |   T1 0.25 V ·  1.5 NTU
T3 1.65 V · 10.0 NTU (Out)  |   T1 0.25 V ·  1.5 NTU""",
         probar=["Cada potenciómetro: patas de los lados a <b>3V3</b> y <b>GND</b> del ESP32. La del centro del de T3 a <b>GPIO36 (VP)</b> y la del de T1 a <b>GPIO39 (VN)</b>.",
                 "Gira cada uno de un extremo al otro: debe ir de 0.0 a 20.0 NTU. Si va al revés, intercambia las patas de los lados.",
                 "En la demo: T3 abajo de 5 NTU = el lote cumple y se usa lluvia (P2); arriba de 5 = Out, P2 se bloquea y sale agua de servicio (P3).",
                 "Cuando funcione, pon <code>USAR_TURBIDEZ_T3_SIM = true</code> y <code>USAR_TURBIDEZ_T1_SIM = true</code> en el firmware."],
         falla=["<b>Siempre 0 o siempre 20:</b> la pata del centro no está en su GPIO, o falta 3V3 / GND.",
                "<b>Mover uno cambia los dos:</b> los dos centros quedaron en la misma fila de la protoboard.",
                "<b>Nunca los conectes a 5 V:</b> GPIO36 y GPIO39 no tienen divisor y se dañarían."]),
    dict(c="04_flujo", n="04", t="Sensores de flujo YF-S401 (×2)", ids=["f1", "f2"],
         lead="Conecta solo los 2 sensores de flujo. F1 va en la caída de T3 (agua de lluvia que da P2) y F2 en la caída de T1 (agua de servicio que da P3).",
         mat="2 YF-S401 · 2 resistencias de 10 kΩ · 2 de 20 kΩ · manguera · una botella de 1 L",
         sal="""=== Prueba 04 · Flujo YF-S401 ===  (escribe r para reiniciar)
F1  1.62 L/min · 0.151 L (889 pulsos)   |   F2  0.00 L/min · 0.000 L (0 pulsos)""",
         probar=["Respeta la flecha del sensor: hacia abajo, en la dirección del agua.",
                 "Sopla suave o pasa agua: los pulsos deben subir. Escribe <b>r</b> para poner los contadores en 0.",
                 "Pasa exactamente 1 L: el número de pulsos es tus pulsos por litro. <code>FLUJO_FACTOR</code> = pulsos ÷ 60 (≈ 98).",
                 "Cuando funcionen, pon <code>USAR_FLUJO_F1</code> y <code>USAR_FLUJO_F2 = true</code>."],
         falla=["<b>Siempre 0:</b> el cable amarillo no está en su pin o el divisor está del lado equivocado.",
                "<b>Cuenta sin agua:</b> un cable suelto agarra ruido. Revisa la GND.",
                "<b>Marca menos de lo real:</b> el caudal es menor a 0.3 L/min (fuera de rango) o hay aire en la manguera."]),
    dict(c="05_rele_bombas", n="05", t="3 bombas con TIP120", ids=["tip"], det=TIP_SVG, det_ancho=True,
         lead="Primero con un LED + 220 Ω en lugar de cada bomba (o la bomba fuera del agua solo 1 s). Después las bombas, siempre sumergidas. En esta prueba cada bomba se apaga sola a los 10 s.",
         mat="3 TIP120 · 3 resistencias de 1 kΩ · 3 de 10 kΩ · 3 diodos 1N4007 · 3 mini bombas 3–5 V · adaptador 5 V 3 A · capacitor 470–1000 µF · mangueras",
         sal="""=== Prueba 05 · Bombas con TIP120 ===
1/2/3 = prender/apagar P1/P2/P3 · 0 = todo apagado · c = ciclo 2 s cada una
P1 · Filter (T2→T3) -> ENCENDIDA
P1 · Filter (T2→T3) -> apagada""",
         probar=["Monitor Serie con <b>Nueva línea</b>. Escribe 1, 2, 3: prende su LED o su bomba.",
                 "Con las bombas en el agua revisa cada ruta: P1 T2→filtro→T3, P2 T3→llave del jardín, P3 T1→llave del jardín.",
                 "Prueba 2 y luego 3: la prueba no deja prender P2 y P3 juntas.",
                 "Mide cuánto tarda en llenar 0.5 L y calcula el caudal real (L/min). Pásalo a <code>CAUDAL_BOMBA_LMIN</code> en <code>servidor/config.py</code>."],
         falla=["<b>La bomba no prende:</b> revisa B · C · E del TIP120 (letras hacia ti), la resistencia de 1 kΩ y el GND común.",
                "<b>La bomba prende sola al arrancar:</b> falta la resistencia de 10 kΩ de base a GND.",
                "<b>El ESP32 se reinicia al prender una bomba:</b> pon el capacitor entre +5 V y GND y revisa el diodo.",
                "<b>La bomba zumba pero no saca agua:</b> tiene aire. Sumérgela completa e inclínala."]),
    dict(c="06_wifi_mqtt", n="06", t="WiFi + MQTT con el servidor", ids=[],
         lead="Sin sensores: el ESP32 se conecta al WiFi y al broker MQTT del servidor de Tlaloc y manda niveles de prueba. La página debe mostrarlo Online.",
         mat="ESP32 · la computadora con servidor\\iniciar.bat prendido · ambos en el mismo WiFi (2.4 GHz)",
         sal="""=== Prueba 06 · WiFi + MQTT ===
Conectando a "MiRed"....
WiFi OK · IP 172.20.10.2 · señal -54 dBm
MQTT 172.20.10.3:1883 ... OK
publicado: T1 60% · T2 45% · T3 78%""",
         probar=["Prende el servidor con <code>servidor\\iniciar.bat</code>. Su ventana imprime <b>En el ESP32 pon: MQTT_SERVIDOR = &quot;…&quot;</b>.",
                 "Pon nombre y contraseña del WiFi y esa IP en la prueba. Súbela.",
                 "Abre <code>http://localhost:5050</code>: el chip debe decir <b>Online</b> y los tanques deben moverse.",
                 "En Control cambia a Manual y prende una bomba: en el Monitor Serie aparece <code>&lt;&lt; tlaloc/p1/cmd : start</code>."],
         falla=["<b>No conecta al WiFi:</b> el ESP32 solo usa 2.4 GHz. En el hotspot del iPhone activa \"Maximizar compatibilidad\".",
                "<b>MQTT falló (-2):</b> IP equivocada, servidor apagado o el Firewall de Windows bloquea Python. La primera vez que arranca el servidor, Windows pregunta: permite redes <b>privadas y públicas</b>.",
                "<b>Red de la escuela:</b> puede aislar los dispositivos. Usa el hotspot del celular para la computadora y el ESP32."]),
    dict(c="07_llave_tactil", n="07", t="Llave del jardín (interruptor)", ids=["touch"], det=TOQUE_SVG,
         lead="Interruptor de enclavamiento entre GPIO33 y GND. Cada cambio (hundir o soltar) abre o cierra la llave. Reemplazó a la llave táctil de aluminio el 29-nov.",
         mat="1 interruptor de enclavamiento 8.5 mm (6 pines) · 2 jumpers",
         sal="""=== Prueba 07 · Llave del jardín (interruptor, GPIO33) ===
Al arrancar el botón está suelto (esto no cuenta como acción)
Botón hundido -> llave ABIERTA
Botón suelto -> llave CERRADA""",
         probar=["Conecta la pata del <b>centro</b> de una fila a GPIO33 y la de la <b>orilla</b> de esa misma fila a GND.",
                 "Hunde el botón: debe decir ABIERTA; suéltalo (o vuelve a presionarlo): CERRADA.",
                 "Escribe <b>v</b> para ver el pin: LOW = hundido, HIGH = suelto.",
                 "Si la dejas abierta, se cierra sola a los 3 min. Cuando funcione, sube otra vez <code>firmware/tlaloc</code>."],
         falla=["<b>Nunca cambia:</b> escribe <b>escanear</b>; el pin que marque 0 con el botón hundido es donde llegó el cable. Ajusta <code>PIN_BOTON</code> / <code>PIN_TOQUE</code>.",
                "<b>Siempre LOW:</b> usaste dos patas que siempre están unidas; prueba centro + la otra orilla.",
                "<b>Cuenta dos veces:</b> sube <code>BOTON_MS</code> a 80."]),
    dict(c="08_leds", n="08", t="LEDs de las llaves (un pin)", ids=["leds"], det=LEDS_SVG, det_ancho=True,
         lead="6 llaves con LED: fregadero, lavabo y ducha siempre azules; inodoro, jardín y lavado azules con servicio y verdes con lluvia filtrada. Todo con GPIO13.",
         mat="1 NPN chico (2N2222 / BC547 / 2N3904) · 1 resistencia de 1 kΩ · 6 de 220 Ω · 6 LEDs azules · 3 LEDs verdes · mini protoboard · cables",
         sal="""=== Prueba 08 · LEDs (GPIO13) ===
g = verde · a = azul · p = parpadeo · 0 = apagado
Ruta LLUVIA FILTRADA (P2): LEDs VERDES
Ruta SERVICIO (P3): LEDs AZULES""",
         probar=["Al arrancar, las 6 llaves deben estar azules.",
                 "Escribe <b>g</b>: inodoro, jardín y lavado cambian a verde; las otras 3 siguen azules.",
                 "Escribe <b>a</b>: todo azul otra vez. <b>p</b> alterna cada segundo.",
                 "Cuando funcione, pon <code>USAR_LEDS = true</code> en el firmware."],
         falla=["<b>Un LED no prende:</b> está al revés (pata larga hacia la resistencia).",
                "<b>Los verdes no prenden:</b> revisa las patas del NPN (E · B · C) y la resistencia de 1 kΩ.",
                "<b>El azul sigue prendido junto con el verde:</b> usaste un TIP120 o tus LEDs azules prenden con poco voltaje; usa un 2N2222 / BC547."]),
]

for P in PRUEBAS:
    carpeta = RAIZ / "pruebas" / P["c"]
    carpeta.mkdir(exist_ok=True)
    ino = f'{P["c"]}.ino'
    diag = f'<section><div class="panel scroll">{esquema(P["ids"], P["t"])}</div><div class="leg">{LEYENDA}</div></section>' if P["ids"] else ""
    det = ""
    if P.get("det"):
        det = f'<section><h2>Detalle del circuito</h2><div class="panel{" scroll" if P.get("det_ancho") else ""}">{P["det"]}</div></section>'
    plom = f'<section><h2>Plomería</h2><div class="panel scroll">{HIDRA_SVG}</div></section>' if P["c"] in ("05_rele_bombas", "04_flujo") else ""
    tab = f'<section><h2>Conexiones</h2>{tabla(P["ids"], con_pwr=P["c"] not in ("05_rele_bombas", "03b_potenciometro", "07_llave_tactil", "08_leds"))}</section>' if P["ids"] else ""
    cuerpo = f'''
<header><a href="../../conexiones/conexiones_tlaloc.html">← Todas las conexiones</a><div class="k" style="margin-top:10px">Prueba {P["n"]}</div>
<h1>{P["t"]}</h1><p class="lead">{P["lead"]}</p><p><b>Necesitas:</b> {P["mat"]}</p></header>
{diag}{det}{tab}{plom}
<section class="grid2">
  <div class="panel"><h2>Subir el programa</h2><ol>{SUBIR.format(ino=ino)}</ol></div>
  <div class="panel"><h2>Lo que debes ver</h2><pre>{P["sal"]}</pre></div>
</section>
<section class="panel"><h2>Cómo probarlo</h2><ol>{"".join(f"<li>{x}</li>" for x in P["probar"])}</ol></section>
<section class="warn"><h3>Si algo falla</h3><ul>{"".join(f"<li>{x}</li>" for x in P["falla"])}</ul></section>
'''
    (carpeta / "conexiones.html").write_text(pagina(f'Tlaloc · Prueba {P["n"]}', cuerpo), encoding="utf-8")

print("ok:", RAIZ / "conexiones" / "conexiones_tlaloc.html", "+", len(PRUEBAS), "guías")
