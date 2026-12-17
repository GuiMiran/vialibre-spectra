"""Genera los casos reservados de la fase 3 (AC-017..AC-022). Datos GTFS-RT sintéticos propios.

Ejecutar:  python reserved/generar.py   (reescribe los .json de este directorio)

Convenciones
- T0 = 2026-12-17T08:00:00Z (09:00 en Europe/Madrid, UTC+1 en invierno). La prueba congela el
  reloj del navegador en T0. Para AC-022 (BR-027, hora peninsular explícita) el navegador está en
  UTC, así que la HH:MM esperada difiere de la UTC y detecta el formateo en la zona del navegador.
  Para la cabecera (BR-028, sin zona explícita; BR-005 usa la hora local) el navegador está en
  Europe/Madrid y ambas lecturas coinciden.
- Forma de OP-006: `header.timestamp` en s; `entity[].vehicle{trip.tripId, position{latitude,
  longitude}?, currentStatus, timestamp, stopId, vehicle{id, label}}` y `entity[].tripUpdate{trip.tripId,
  delay?, stopTimeUpdate[{stopId, arrival{time, delay}}]}`. Números de tren, tripId y stopId son cadenas;
  los timestamps son números (s).
- Cada caso trae `turnos`: el turno k es la k-ésima respuesta de `/posiciones` y de `/retrasos`
  (contadores independientes; tras el último se repite el último). `{"__status": 502}` = fallo del relé.
- Las coordenadas salen de estaciones reales de `app/rodalies/data/base-cat.json` invirtiendo la
  proyección Mercator de BR-022; las posiciones esperadas se recalculan hacia delante con la
  `proyeccion` congelada en cada caso (tolerancia ±1 unidad del plano).
"""
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

DIR = Path(__file__).resolve().parent
BASE_CAT = DIR.parents[2] / "app" / "rodalies" / "data" / "base-cat.json"
T0 = datetime(2026, 12, 17, 8, 0, 0, tzinfo=timezone.utc)
T0_S = int(T0.timestamp())
MADRID = timezone(timedelta(hours=1))  # diciembre: CET, sin horario de verano

_cat = json.loads(BASE_CAT.read_text(encoding="utf-8"))
PROY = _cat["proyeccion"]
ESCALA_KM = _cat["escalaKm"]
EST = _cat["estaciones"]
ESC, (TX, TY) = PROY["escala"], PROY["traslacion"]


# ---------------------------------------------------------------- proyección (BR-022)

def proyectar(lat, lon):
    lam, phi = math.radians(lon), math.radians(lat)
    return ESC * lam + TX, TY - ESC * math.log(math.tan(math.pi / 4 + phi / 2))


def desproyectar(x, y):
    lam = (x - TX) / ESC
    phi = 2 * math.atan(math.exp((TY - y) / ESC)) - math.pi / 2
    return round(math.degrees(phi), 6), round(math.degrees(lam), 6)


def latlon_est(stop_id):
    e = EST[stop_id]
    return desproyectar(e["x"], e["y"])


def xy(lat, lon):
    x, y = proyectar(lat, lon)
    return round(x, 3), round(y, 3)


def hhmm(ts_s):
    return datetime.fromtimestamp(ts_s, tz=MADRID).strftime("%H:%M")


def iso(ts_s):
    return datetime.fromtimestamp(ts_s, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- feeds

def veh(label, trip, ts, stop, pos=None, status="IN_TRANSIT_TO", vid=None):
    v = {"trip": {"tripId": trip}, "currentStatus": status, "timestamp": ts, "stopId": stop,
         "vehicle": {"id": vid or label.split("-")[1], "label": label}}
    if pos is not None:
        v["position"] = {"latitude": pos[0], "longitude": pos[1]}
    return {"id": f"VP_{label}", "vehicle": v}


def tu(trip, delay=None, stop=None, arr=None):
    t = {"trip": {"tripId": trip}}
    if delay is not None:
        t["delay"] = delay
    if stop is not None:
        t["stopTimeUpdate"] = [{"stopId": stop, "arrival": {"time": arr, "delay": delay or 0}}]
    return {"id": f"TU_{trip}", "tripUpdate": t}


def feed(ts, entidades):
    return {"header": {"gtfsRealtimeVersion": "2.0", "incrementality": "FULL_DATASET", "timestamp": ts},
            "entity": entidades}


def caso(nombre, desc, turnos, esperado):
    d = {"descripcion": desc, "t0": iso(T0_S), "t0_ms": T0_S * 1000,
         "proyeccion": PROY, "escalaKm": ESCALA_KM, "turnos": turnos, "esperado": esperado}
    (DIR / f"{nombre}.json").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- AC-017 posiciones

def ac017():
    h = T0_S - 12
    p_r1 = latlon_est("79404")  # Badalona
    madrid = (40.40685, -3.690595)  # Madrid-Atocha: C4 de Cercanías Madrid, no Rodalies
    pos = feed(h, [
        veh("R1-25817", "5150J25817", h - 5, "79500", pos=p_r1),
        veh("R4-28433", "5150J28433", h - 8, "78700", pos=None),
        veh("C4-34021", "1001J34021C4", h - 4, "18000", pos=madrid),
    ])
    ret = feed(h, [tu("5150J25817", 120, "79500", T0_S + 300), tu("5150J28433", 60, "78700", T0_S + 240),
                   tu("1001J34021C4", 900, "18000", T0_S + 200)])
    caso("ac017", "R1 con posición (Badalona), R4 sin posición, C4 de Madrid (no Rodalies).",
         [{"posiciones": pos, "retrasos": ret}],
         {"marcadores": ["25817"], "linea": {"25817": "R1"}, "xy": {"25817": xy(*p_r1)},
          "ausentes": ["28433", "34021"], "sin_posicion": 1, "tolerancia": 1.0})


# ---------------------------------------------------------------- AC-018 retrasos

def ac018():
    h = T0_S - 15
    a, b, d = latlon_est("71801"), latlon_est("79100"), latlon_est("78710")  # Sants, Granollers C., Terrassa Est
    pos = feed(h, [
        veh("R2-77411", "5150J77411", h - 3, "71802", pos=a),
        veh("R3-15209", "5150J15209", h - 6, "79109", pos=b),
        veh("R4-28150", "5150J28150", h - 2, "78700", pos=d),
    ])
    ret = feed(h, [tu("5150J77411", 1560, "71802", T0_S + 1800),
                   tu("5150J28150", 0, "78700", T0_S + 120)])  # R3 sin tripUpdate
    caso("ac018", "R2 con delay 1560 s, R3 sin tripUpdate (retraso desconocido), R4 con delay 0.",
         [{"posiciones": pos, "retrasos": ret}],
         {"grave": "77411", "desconocido": "15209", "puntual": "28150", "texto_retraso": "+26 min",
          "texto_desconocido": "sin dato de retraso", "total_mapa": "3", "total_retrasos": "1", "mediana": "26",
          "filas_contienen": ["77411"], "filas_excluyen": ["15209"]})


# ---------------------------------------------------------------- AC-019 velocidad

def ac019():
    # Martorell Central y un punto a 0,40 km en el plano (dirección +x, −y: 3-4-5).
    x1, y1 = EST["72209"]["x"], EST["72209"]["y"]
    d = 0.40 * ESCALA_KM
    ux, uy = 0.6, -0.8
    p1 = desproyectar(x1, y1)
    p2 = desproyectar(x1 + ux * d, y1 + uy * d)
    (ax, ay), (bx, by) = xy(*p1), xy(*p2)
    dist_km = math.hypot(bx - ax, by - ay) / ESCALA_KM
    ts1, ts2 = T0_S - 8, T0_S + 12  # 20 s entre observaciones
    turnos = []
    for ts, p in ((ts1, p1), (ts2, p2)):
        turnos.append({"posiciones": feed(ts + 2, [veh("R8-80719", "5150J80719", ts, "72210", pos=p)]),
                       "retrasos": feed(ts + 2, [tu("5150J80719", 0, "72210", T0_S + 600)])})
    caso("ac019", "R8 observado dos veces con 20 s y 0,40 km de separación (dirección +x, −y).", turnos,
         {"tren": "80719", "kmh": round(dist_km / (20 / 3600), 2), "tolerancia_kmh": 5,
          "texto_una_observacion": "calculando…", "xy1": [ax, ay], "xy2": [bx, by], "direccion": [ux, uy],
          "dist_km": round(dist_km, 4)})


# ---------------------------------------------------------------- AC-020 frescura y caídas

def ac020():
    p = latlon_est("79500")  # Mataró
    for nombre, edad in (("ac020_180", 180), ("ac020_181", 181)):
        h = T0_S - edad
        pos = feed(h, [veh("R1-25866", "5150J25866", h - 4, "79502", pos=p)])
        ret = feed(h, [tu("5150J25866", 0, "79502", T0_S + 300)])
        txt = (f"En vivo · Renfe Rodalies, datos de las {hhmm(h)}" if edad <= 180
               else f"Renfe no responde. Últimos datos de las {hhmm(h)}")
        caso(nombre, f"header.timestamp con {edad} s de antigüedad respecto al reloj del navegador.",
             [{"posiciones": pos, "retrasos": ret}],
             {"edad_s": edad, "cabecera": txt, "hhmm": hhmm(h), "hhmm_utc_incorrecta":
              datetime.fromtimestamp(h, tz=timezone.utc).strftime("%H:%M")})

    h = T0_S - 10
    pa, pb = latlon_est("79404"), latlon_est("77006")  # Badalona, Granollers-Canovelles
    pos = feed(h, [veh("R1-25870", "5150J25870", h - 3, "79403", pos=pa),
                   veh("R2-77455", "5150J77455", h - 5, "77005", pos=pb)])
    ret = feed(h, [tu("5150J25870", 420, "79403", T0_S + 200), tu("5150J77455", 0, "77005", T0_S + 260)])
    caso("ac020_502", "Turno 1 válido; turno 2 el relé responde 502 en /posiciones y /retrasos.",
         [{"posiciones": pos, "retrasos": ret}, {"posiciones": {"__status": 502}, "retrasos": {"__status": 502}}],
         {"xy": {"25870": xy(*pa), "77455": xy(*pb)}, "tolerancia": 1.0, "aviso_tras_502": True,
          "aviso_inicial": False})


# ---------------------------------------------------------------- AC-021 atribución

def ac021():
    h = T0_S - 10
    p = latlon_est("71705")  # Castelldefels
    pos = feed(h, [veh("R2-77302", "5150J77302", h - 2, "71704", pos=p)])
    ret = feed(h, [tu("5150J77302", 0, "71704", T0_S + 120)])
    caso("ac021", "Turno válido y después 502 (la atribución debe seguir visible).",
         [{"posiciones": pos, "retrasos": ret}, {"posiciones": {"__status": 502}, "retrasos": {"__status": 502}}],
         {"atribucion": "Datos: Renfe (CC BY 4.0) · Límites: © IGN (CC BY 4.0) · App no oficial · "
                        "Referencia: Vía libre, de Álvaro Hernández",
          "fragmentos": ["Datos: Renfe (CC BY 4.0)", "no oficial", "Vía libre", "Álvaro Hernández"],
          "banda_simulacion_visible": False})


# ---------------------------------------------------------------- AC-022 línea y próxima estación

def ac022():
    h = T0_S - 10
    p_r2, p_r11 = latlon_est("79009"), latlon_est("72305")  # El Clot, L'Hospitalet de Llobregat
    llegada = T0_S + 7 * 60   # 08:07:00Z -> 09:07 peninsular
    otra = T0_S + 23 * 60     # distractor
    pos = feed(h, [veh("R2-77620", "5150J77620", h - 4, "71802", pos=p_r2),
                   veh("R11-34110", "5150J34110", h - 6, "71801", pos=p_r11)])
    ret = feed(h, [tu("5150J77620", 180, "71802", llegada), tu("5150J34110", 60, "71801", otra)])
    caso("ac022", "R2 en El Clot hacia Passeig de Gràcia (llegada 08:07Z); R11 distractor hacia Sants.",
         [{"posiciones": pos, "retrasos": ret}],
         {"tren": "77620", "linea": "R2", "proxima": EST["71802"]["n"], "hhmm": hhmm(llegada),
          "hhmm_utc_incorrecta": datetime.fromtimestamp(llegada, tz=timezone.utc).strftime("%H:%M"),
          "distractor": {"tren": "34110", "proxima": EST["71801"]["n"], "hhmm": hhmm(otra)}})


if __name__ == "__main__":
    for f in (ac017, ac018, ac019, ac020, ac021, ac022):
        f()
    print("Casos regenerados en", DIR)
