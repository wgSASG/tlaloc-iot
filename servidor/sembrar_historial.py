"""Carga 14 días de historial SIMULADO en la base de datos (para presentar sin hardware).

Deja un evento "Simulated history loaded" para que siempre se sepa que no son datos reales.
Uso:  .venv/bin/python sembrar_historial.py            (Mac; en Windows: .venv-win\\Scripts\\python sembrar_historial.py)
      .venv/bin/python sembrar_historial.py --borrar   (borra TODO el historial antes de sembrar)
Desde 2026-11-27: F1 = caída de T3 (lluvia) y F2 = caída de T1 (servicio). Un historial sembrado antes
contaba F2 como salida general: vuelve a sembrar con --borrar para que Usage no cuente doble.
"""
import datetime as dt
import random
import sys

from db import BD

random.seed(7)
bd = BD()
print("Base:", bd.descripcion())
if "--borrar" in sys.argv:
    for t in ("lecturas", "bombeos", "evaluaciones", "eventos", "alertas", "solicitudes"):
        bd.ejecutar(f"DELETE FROM {t}")
    print("Historial borrado.")

CAP = 2.26
ahora = dt.datetime.now().replace(second=0, microsecond=0)
inicio = ahora - dt.timedelta(days=14)
nivel = {"t1": 2.8, "t2": 1.0, "t3": 2.6}
f1 = f2 = 0.0
filas, bombeos, eventos, evals = [], [], [], []

# Plan de cada día: lluvias, usos y transferencias
t = inicio
lluvias = set()
for d in range(15):
    dia = (inicio + dt.timedelta(days=d)).date()
    if random.random() < 0.38:
        lluvias.add((dia, random.randint(13, 19)))
tormenta = (ahora - dt.timedelta(days=5)).date()
lluvias.add((tormenta, 16))

corriendo = None
fin_corrida = None
lote_turbio = False
while t <= ahora:
    p = {"p1": 0, "p2": 0, "p3": 0}
    hora = t.hour
    fin_semana = t.weekday() >= 5
    # Lluvia: 50 min sube T2
    if (t.date(), hora) in lluvias and t.minute < 50:
        nivel["t2"] = min(CAP * 0.97, nivel["t2"] + 0.035)
        if t.minute == 0:
            eventos.append((t, "rain", f"Rain event: T2 +1.6 L in 50 min", "Level sensor"))
        if t.date() == tormenta:
            lote_turbio = True
    # Usos: mañana y tarde (más en fin de semana); P2 si T3 tiene agua, si no P3
    uso = 0.0
    if hora in (8, 19) and t.minute < 2:
        uso = (0.42 if fin_semana else 0.36) * random.uniform(0.8, 1.2)
    if uso and not corriendo:
        bomba = "p2" if nivel["t3"] > CAP * 0.25 and not lote_turbio else "p3"
        if fin_semana and bomba == "p2" and random.random() < 0.6:
            bomba = "p3"
        tq = "t3" if bomba == "p2" else "t1"
        x = min(uso, nivel[tq] - CAP * 0.2)
        if x > 0.05:
            nivel[tq] -= x
            if bomba == "p2":        # F1 = caída de T3 (lluvia filtrada)
                f1 += x
            else:                    # F2 = caída de T1 (servicio)
                f2 += x
            p[bomba] = 1
            bombeos.append((bomba, t, t + dt.timedelta(seconds=int(x / 2 * 60) + 2), round(x, 2), "tap-automatic", "tap"))
    # Transferencia P1 cuando hay lluvia en T2 y lugar en T3 (cada 30 min)
    if t.minute % 30 == 0 and hora not in [h for (dd, h) in lluvias if dd == t.date()]:
        x = min(nivel["t2"] - CAP * 0.2, CAP * 0.9 - nivel["t3"])
        if x > 0.3:
            nivel["t2"] -= x
            nivel["t3"] += x * 0.97
            p["p1"] = 1
            bombeos.append(("p1", t, t + dt.timedelta(seconds=int(x / 2 * 60) + 2), round(x, 2), "assisted", "full"))
            eventos.append((t, "transfer", f"P1 moved {x:.1f} L from T2 through the filter to T3", "Control system"))
            te = t + dt.timedelta(minutes=1)
            if lote_turbio:
                evals.append((te, "treatment", 6.4, 7.8))
                eventos.append((te, "held", "Turbidity 7.8 NTU in T3 after storm → batch held, needs extra treatment", "Rules · alert sent"))
            else:
                ph, ntu = round(random.uniform(6.7, 7.1), 1), round(random.uniform(2.6, 4.0), 1)
                evals.append((te, "meets", ph, ntu))
                eventos.append((te, "evaluation", f"Filtered batch evaluated in T3: pH {ph}, {ntu} NTU → meets set criteria", "Rules"))
    if lote_turbio and t.date() > tormenta and hora == 10 and t.minute == 0:
        lote_turbio = False
        evals.append((t, "meets", 6.9, 3.6))
        eventos.append((t, "evaluation", "Filtered batch evaluated in T3 after filter check: pH 6.9, 3.6 NTU → meets set criteria", "Rules"))
    # Red de agua: válvula de flotador rellena T1
    if nivel["t1"] < CAP * 0.5:
        nivel["t1"] += 0.03
    ph3 = (6.4 if lote_turbio else 6.9) + random.uniform(-0.08, 0.08)
    ntu3 = (7.8 if lote_turbio else 3.2) + random.uniform(-0.3, 0.3)
    pct = {k: v / CAP * 100 for k, v in nivel.items()}
    filas.append((t, pct["t1"], pct["t2"], pct["t3"], nivel["t1"], nivel["t2"], nivel["t3"],
                  3 + 20 * (1 - pct["t1"] / 100), 3 + 20 * (1 - pct["t2"] / 100), 3 + 20 * (1 - pct["t3"] / 100),
                  7.3 + random.uniform(-0.05, 0.05), ph3, ntu3, 0.0, 0.0, round(f1, 3), round(f2, 3), p["p1"], p["p2"], p["p3"],
                  1.5 + random.uniform(-0.2, 0.2)))     # turbidez SIMULADA de T1 (potenciómetro)
    t += dt.timedelta(minutes=1)

print(f"Insertando {len(filas)} lecturas, {len(bombeos)} corridas, {len(evals)} evaluaciones ...")
COLS = ("ts, t1_pct, t2_pct, t3_pct, t1_l, t2_l, t3_l, t1_cm, t2_cm, t3_cm, ph_t1, ph_t3, ntu_t3, "
        "f1_lmin, f2_lmin, f1_total_l, f2_total_l, p1, p2, p3, ntu_t1")
if not bd.tiene_columna("lecturas", "ntu_t1"):
    sys.exit("Falta la columna lecturas.ntu_t1: corre servidor/schema.sql otra vez (con root) y vuelve a intentar.")
for i in range(0, len(filas), 300):
    bloque = filas[i:i + 300]
    marcas = ",".join(["(" + ",".join(["%s"] * 21) + ")"] * len(bloque))
    bd.ejecutar(f"INSERT INTO lecturas ({COLS}) VALUES {marcas}", [x for f in bloque for x in f])
for b in bombeos:
    bd.ejecutar("INSERT INTO bombeos (bomba, inicio, fin, litros, origen, motivo_fin) VALUES (%s,%s,%s,%s,%s,%s)", b)
for e in evals:
    bd.ejecutar("INSERT INTO evaluaciones (ts, estado, ph, ntu, muestras) VALUES (%s,%s,%s,%s,12)", e)
for e in sorted(eventos):
    bd.ejecutar("INSERT INTO eventos (ts, tipo, texto, fuente) VALUES (%s,%s,%s,%s)", e)
bd.ejecutar("INSERT INTO eventos (ts, tipo, texto, fuente) VALUES (%s,%s,%s,%s)",
            (ahora, "system", "Simulated history loaded (14 days) for the demo", "sembrar_historial.py"))
print("Listo. Reinicia el servidor para que tome los totales de flujo.")
