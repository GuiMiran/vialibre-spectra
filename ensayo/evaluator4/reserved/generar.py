"""Genera el caso reservado del paquete 004 (AC-028..AC-030). Datos GTFS-RT sintéticos propios.

Ejecutar:  python reserved/generar.py   (reescribe rutas.json)

Tres trenes de líneas distintas (R1, R2, R4), con posición, en estaciones reales de
app/rodalies/data/base-cat.json (lat/lon obtenidas invirtiendo la Mercator de BR-022).
Mismo formato que evaluator3/reserved: `turnos[k]` = k-ésima respuesta de /posiciones y /retrasos.
"""
import json
import math
from datetime import datetime, timezone
from pathlib import Path

DIR = Path(__file__).resolve().parent
BASE_CAT = DIR.parents[2] / "app" / "rodalies" / "data" / "base-cat.json"
T0 = datetime(2026, 12, 17, 8, 0, 0, tzinfo=timezone.utc)
T0_S = int(T0.timestamp())

_cat = json.loads(BASE_CAT.read_text(encoding="utf-8"))
ESC, (TX, TY) = _cat["proyeccion"]["escala"], _cat["proyeccion"]["traslacion"]
EST = _cat["estaciones"]


def latlon(stop):
    e = EST[stop]
    lam = (e["x"] - TX) / ESC
    phi = 2 * math.atan(math.exp((TY - e["y"]) / ESC)) - math.pi / 2
    return round(math.degrees(phi), 6), round(math.degrees(lam), 6)


TRENES = [("R1-25821", "5150J25821", "79500"),   # Mataró
          ("R2-27104", "5150J27104", "71801"),   # Barcelona-Sants
          ("R4-28437", "5150J28437", "78700")]   # Terrassa Estació del Nord


def main():
    pos = {"header": {"gtfsRealtimeVersion": "2.0", "incrementality": "FULL_DATASET", "timestamp": T0_S - 12},
           "entity": []}
    ret = {"header": {"gtfsRealtimeVersion": "2.0", "incrementality": "FULL_DATASET", "timestamp": T0_S - 12},
           "entity": []}
    for label, trip, stop in TRENES:
        lat, lon = latlon(stop)
        pos["entity"].append({"id": f"VP_{label}", "vehicle": {
            "trip": {"tripId": trip}, "currentStatus": "IN_TRANSIT_TO", "timestamp": T0_S - 15, "stopId": stop,
            "vehicle": {"id": label.split("-")[1], "label": label},
            "position": {"latitude": lat, "longitude": lon}}})
        ret["entity"].append({"id": f"TU_{trip}", "tripUpdate": {"trip": {"tripId": trip}, "delay": 60,
                              "stopTimeUpdate": [{"stopId": stop, "arrival": {"time": T0_S + 300, "delay": 60}}]}})
    caso = {"descripcion": "Tres trenes con posición en R1, R2 y R4; base para AC-028..AC-030.",
            "t0": T0.strftime("%Y-%m-%dT%H:%M:%SZ"), "t0_ms": T0_S * 1000,
            "turnos": [{"posiciones": pos, "retrasos": ret}],
            "esperado": {"marcadores": sorted(l.split("-")[1] for l, _, _ in TRENES),
                         "lineas": {k: v["color"] for k, v in _cat["lineas"].items()}}}
    (DIR / "rutas.json").write_text(json.dumps(caso, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
