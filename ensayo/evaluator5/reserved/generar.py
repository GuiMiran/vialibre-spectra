"""Genera los casos reservados del paquete 010 (AC-031..AC-035). Datos sintéticos propios.

Ejecutar:  python reserved/generar.py   (reescribe los .json de este directorio)

Convenciones
- T0 = 2026-12-18T12:40:00Z = 13:40 en Europe/Madrid (CET, UTC+1). La prueba congela el reloj del
  navegador en T0 y pone el navegador en zona UTC: la fecha de servicio (20261218) y la medianoche
  local deben calcularse en Europe/Madrid (BR-033/BR-034), no en la zona del navegador ni en UTC.
- Medianoche Europe/Madrid del 2026-12-18 = 2026-12-17T23:00:00Z. Con medianoche UTC el resultado se
  desplaza 60 min, lo que cualquier prueba detecta.
- Forma de OP-006 (igual que evaluator3): `entity[].vehicle{trip.tripId, position, currentStatus,
  timestamp, stopId, vehicle{id, label}}` y `entity[].tripUpdate{trip.tripId, delay?, stopTimeUpdate[
  {stopId, arrival{time, delay?}}]}`. tripId con forma real `5151V25426R2` (prefijo de servicio de
  5 caracteres + número + línea). Sin `delay` no se incluye ni `tripUpdate.delay` ni `arrival.delay`.
- Horario (BR-032): `{fecha, generado, fuente, viajes: {trip_id: {stop_id: segundos desde la
  medianoche local}}}`. `horario` = null significa HTTP 404.
- stopIds y posiciones de estaciones reales de `app/rodalies/data/base-cat.json` (Mercator inversa).
"""
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

DIR = Path(__file__).resolve().parent
BASE_CAT = DIR.parents[2] / "app" / "rodalies" / "data" / "base-cat.json"
MAD = ZoneInfo("Europe/Madrid")
T0 = datetime(2026, 12, 18, 12, 40, 0, tzinfo=timezone.utc)
T0_S = int(T0.timestamp())
FECHA = T0.astimezone(MAD).strftime("%Y%m%d")                       # 20261218
MEDIANOCHE = int(datetime(2026, 12, 18, tzinfo=MAD).timestamp())     # 2026-12-17T23:00Z
MEDIANOCHE_UTC = int(datetime(2026, 12, 18, tzinfo=timezone.utc).timestamp())
assert FECHA == "20261218" and MEDIANOCHE == T0_S - (13 * 3600 + 40 * 60)

_cat = json.loads(BASE_CAT.read_text(encoding="utf-8"))
PROY, EST = _cat["proyeccion"], _cat["estaciones"]
ESC, (TX, TY) = PROY["escala"], PROY["traslacion"]


def desproyectar(x, y):
    lam = (x - TX) / ESC
    phi = 2 * math.atan(math.exp((TY - y) / ESC)) - math.pi / 2
    return round(math.degrees(phi), 6), round(math.degrees(lam), 6)


def pos(stop):
    return desproyectar(EST[stop]["x"], EST[stop]["y"])


def hms(h, m, s=0):
    return h * 3600 + m * 60 + s


def js_round(x):
    """Math.round de JS (BR-002: redondeo al minuto más cercano; −1,5 → −1)."""
    return math.floor(x + 0.5)


def iso(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def veh(label, trip, stop, at):
    assert stop in EST and at in EST, (stop, at)
    return {"id": f"VP_{label}", "vehicle": {
        "trip": {"tripId": trip}, "currentStatus": "IN_TRANSIT_TO", "timestamp": T0_S - 20, "stopId": stop,
        "vehicle": {"id": label.split("-")[1], "label": label},
        "position": dict(zip(("latitude", "longitude"), pos(at)))}}


def tu(trip, stop, arr, delay=None):
    assert stop in EST
    llegada = {"time": arr}
    t = {"trip": {"tripId": trip}, "stopTimeUpdate": [{"stopId": stop, "arrival": llegada}]}
    if delay is not None:
        t["delay"] = delay
        llegada["delay"] = delay
    return {"id": f"TU_{trip}", "tripUpdate": t}


def feed(entidades):
    return {"header": {"gtfsRealtimeVersion": "2.0", "incrementality": "FULL_DATASET", "timestamp": T0_S - 15},
            "entity": entidades}


def horario(viajes, fecha=FECHA):
    return {"fecha": fecha, "generado": "2026-12-18T03:12:00+01:00",
            "fuente": "Renfe · Horarios cercanías (GTFS) · sintético evaluator5", "viajes": viajes}


def caso(nombre, desc, trenes, h, esperado):
    """trenes: lista de (vehicle, tripUpdate|None)."""
    pos_ = feed([v for v, _ in trenes])
    ret = feed([t for _, t in trenes if t is not None])
    d = {"descripcion": desc, "t0": iso(T0_S), "t0_ms": T0_S * 1000, "t0_madrid": T0.astimezone(MAD).isoformat(),
         "fecha_servicio": FECHA, "medianoche_madrid": iso(MEDIANOCHE), "proyeccion": PROY,
         "turnos": [{"posiciones": pos_, "retrasos": ret}], "horario": h, "esperado": esperado}
    (DIR / f"{nombre}.json").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def est_min(arr, prog, medianoche=MEDIANOCHE):
    return js_round((arr - (medianoche + prog)) / 60)


# ---------------------------------------------------------------- AC-031

def ac031():
    trip, prog, arr = "5151V25426R2", hms(13, 24), MEDIANOCHE + hms(13, 42)
    assert est_min(arr, prog) == 18 and est_min(arr, prog, MEDIANOCHE_UTC) == -42
    h = horario({trip: {"71801": hms(13, 19), "71802": prog, "79404": hms(13, 38)},
                 "5151V25428R2": {"71802": hms(13, 54)}})
    caso("ac031", "R2 sin delay: llegada prevista 13:42 a Passeig de Gràcia, programada 13:24 → +18 estimado.",
         [(veh("R2-25426", trip, "71802", "71801"), tu(trip, "71802", arr))], h,
         {"tren": "25426", "min": 18, "texto": "+18 min", "nivel": "grave", "en_llegadas": True,
          "fuente": "estimado con el horario oficial", "con_medianoche_utc": -42})


# ---------------------------------------------------------------- AC-032

def ac032():
    trip, prog = "5151V25530R1", hms(13, 30)
    arr = MEDIANOCHE + prog + 18 * 60
    h = horario({trip: {"79403": prog}})
    caso("ac032", "R1 con delay 300 s y horario que daría +18 min: manda el publicado (+5).",
         [(veh("R1-25530", trip, "79403", "79404"), tu(trip, "79403", arr, delay=300))], h,
         {"tren": "25530", "min": 5, "texto": "+5 min", "nivel": "leve", "fuente": "publicado por Renfe",
          "estimacion_ignorada": "+18 min", "prohibido_en_ficha": "estimado"})


# ---------------------------------------------------------------- AC-033

def ac033():
    trip, prog = "5151V28150R4", hms(13, 24)
    arr = MEDIANOCHE + hms(13, 42)
    ctrl = "5151V25870R1"
    trenes = [(veh("R4-28150", trip, "78700", "78710"), tu(trip, "78700", arr)),
              (veh("R1-25870", ctrl, "79502", "79500"), tu(ctrl, "79502", MEDIANOCHE + hms(13, 50), delay=420))]
    comun = {"tren": "28150", "nivel": "desconocido", "texto": "sin dato de retraso", "en_llegadas": False,
             "control": {"tren": "25870", "texto": "+7 min"}}
    caso("ac033_404", "El horario responde 404: el tren sin delay queda «sin dato de retraso».", trenes, None,
         {**comun, "horario_dia": "Horario del día no disponible"})
    caso("ac033_otrafecha", "Horario del 2026-12-17 (ayer en Madrid) con el viaje: no se usa (INV-013).", trenes,
         horario({trip: {"78700": prog}}, fecha="20261217"),
         {**comun, "horario_dia": "Horario del 2026-12-17"})

    # Viaje ausente y parada ausente; un tercer tren sí está (control de que el horario se cargó).
    t_aus, t_par, t_ok = "5151V77411R2", "5151V15209R3", "5151V80719R8"
    h = horario({t_par: {"79100": hms(13, 30)},                     # el tren va a 79109: parada ausente
                 t_ok: {"72210": hms(13, 38)},
                 "5151V99901R2": {"71802": hms(13, 24)}})
    caso("ac033_ausente", "Horario de hoy válido; un viaje no figura y otro no tiene su parada.",
         [(veh("R2-77411", t_aus, "71802", "71801"), tu(t_aus, "71802", MEDIANOCHE + hms(13, 42))),
          (veh("R3-15209", t_par, "79109", "79100"), tu(t_par, "79109", MEDIANOCHE + hms(13, 41))),
          (veh("R8-80719", t_ok, "72210", "72209"), tu(t_ok, "72210", MEDIANOCHE + hms(13, 45)))], h,
         {"desconocidos": ["77411", "15209"], "nivel": "desconocido", "texto": "sin dato de retraso",
          "control": {"tren": "80719", "texto": "+7 min", "nivel": "leve"},
          "horario_dia_contiene": ["2026-12-18", "18/12/2026", "18-12-2026", "20261218", "18 de diciembre"],
          "horario_dia_no": "no disponible"})


# ---------------------------------------------------------------- AC-034

def ac034():
    trip, prog = "5151V25817R1", hms(13, 50)
    arr = MEDIANOCHE + prog - 90
    assert est_min(arr, prog) == -1
    h = horario({trip: {"79500": prog}})
    caso("ac034", "R1 sin delay con llegada prevista 90 s antes de la programada → «1 min adelantado».",
         [(veh("R1-25817", trip, "79500", "79404"), tu(trip, "79500", arr))], h,
         {"tren": "25817", "texto": "1 min adelantado", "nivel": "normal", "en_llegadas": False,
          "incorrectos": ["2 min adelantado", "+18 min"]})


# ---------------------------------------------------------------- AC-035

def ac035():
    trip = "5151V77528R4"
    h = horario({trip: {"78700": hms(13, 30)}})
    caso("ac035", "Etiqueta real R4-77528-PLATF.(1) con tripId 5151V77528R4 y delay publicado de 600 s.",
         [(veh("R4-77528-PLATF.(1)", trip, "78700", "78710"),
           tu(trip, "78700", MEDIANOCHE + hms(13, 40), delay=600))], h,
         {"tren": "77528", "texto": "+10 min", "etiqueta": "R4-77528-PLATF.(1)", "prohibido": "PLATF"})


if __name__ == "__main__":
    for f in (ac031, ac032, ac033, ac034, ac035):
        f()
    print("casos generados en", DIR)
