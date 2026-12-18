"""Genera los casos reservados del paquete 011 (AC-037..AC-040). Datos sintéticos propios.

Ejecutar:  python reserved/generar.py   (reescribe los .json de este directorio)

Convenciones (las mismas que evaluator5, sin importarlo)
- T0 = 2026-12-18T13:10:00Z = 14:10 en Europe/Madrid (CET). Se acerca a la observación de producción
  (14:13). El navegador va en zona UTC: la medianoche local y la fecha de servicio salen en Madrid.
- Medianoche Europe/Madrid del 2026-12-18 = 2026-12-17T23:00:00Z.
- Forma del feed (OP-006, igual que evaluator3/evaluator5). Sin `delay` publicado no hay ni
  `tripUpdate.delay` ni `arrival.delay`.
- Horario (BR-032): `{fecha, generado, fuente, viajes: {trip_id: {stop_id: s desde medianoche}}}`.
  «Última llegada programada del viaje» (BR-038) = máximo de los valores del viaje.
- stopIds y posiciones tomados de los casos de evaluator5 (pares parada → posición de la estación
  anterior); no se lee app/.
"""
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

DIR = Path(__file__).resolve().parent
MAD = ZoneInfo("Europe/Madrid")
T0 = datetime(2026, 12, 18, 13, 10, 0, tzinfo=timezone.utc)
T0_S = int(T0.timestamp())
FECHA = T0.astimezone(MAD).strftime("%Y%m%d")
MEDIANOCHE = int(datetime(2026, 12, 18, tzinfo=MAD).timestamp())
assert FECHA == "20261218" and MEDIANOCHE == T0_S - (14 * 3600 + 10 * 60)

# (stopId del vehículo, posición) — de ensayo/evaluator5/reserved/*.json
HUECOS = [("71802", (41.379792, 2.141002)), ("79403", (41.445992, 2.248763)),
          ("78700", (41.567614, 2.039738)), ("79502", (41.533297, 2.445559)),
          ("79109", (41.599626, 2.291179)), ("72210", (41.47921, 1.925481))]
OTRAS = ["71801", "79404", "78710", "79500", "79100", "72209"]  # paradas válidas para rellenar el viaje


def hms(h, m, s=0):
    return h * 3600 + m * 60 + s


def js_round(x):
    return math.floor(x + 0.5)


def iso(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def veh(label, trip, hueco):
    stop, (lat, lon) = HUECOS[hueco]
    return {"id": f"VP_{label}", "vehicle": {
        "trip": {"tripId": trip}, "currentStatus": "IN_TRANSIT_TO", "timestamp": T0_S - 20, "stopId": stop,
        "vehicle": {"id": label.split("-")[1], "label": label},
        "position": {"latitude": lat, "longitude": lon}}}


def tu(trip, hueco, arr, delay=None):
    llegada = {"time": arr}
    t = {"trip": {"tripId": trip}, "stopTimeUpdate": [{"stopId": HUECOS[hueco][0], "arrival": llegada}]}
    if delay is not None:
        t["delay"] = delay
        llegada["delay"] = delay
    return {"id": f"TU_{trip}", "tripUpdate": t}


def feed(entidades):
    return {"header": {"gtfsRealtimeVersion": "2.0", "incrementality": "FULL_DATASET", "timestamp": T0_S - 15},
            "entity": entidades}


class Caso:
    def __init__(self, nombre, desc):
        self.nombre, self.desc, self.trenes, self.viajes, self.esperado = nombre, desc, [], {}, {"trenes": {}}

    def tren(self, linea, num, hueco, prog_parada, llegada, otras=None, delay=None, esperado=None):
        """prog_parada: hora programada en la parada de stopTimeUpdate[0]; otras: {stop: hora} del viaje."""
        trip = f"5151V{num}{linea}"
        stop = HUECOS[hueco][0]
        self.viajes[trip] = {**(otras or {}), stop: prog_parada}
        arr = MEDIANOCHE + llegada
        self.trenes.append((veh(f"{linea}-{num}", trip, hueco), tu(trip, hueco, arr, delay)))
        ultima = max(self.viajes[trip].values())
        info = {"tripId": trip, "estimado_min": js_round((arr - (MEDIANOCHE + prog_parada)) / 60),
                "publicado_min": None if delay is None else js_round(delay / 60),
                "llegada_menos_ultima_min": js_round((arr - (MEDIANOCHE + ultima)) / 60)}
        self.esperado["trenes"][num] = {**info, **(esperado or {})}
        return info

    def guardar(self, **extra):
        self.esperado.update(extra)
        d = {"descripcion": self.desc, "t0": iso(T0_S), "t0_ms": T0_S * 1000,
             "t0_madrid": T0.astimezone(MAD).isoformat(), "fecha_servicio": FECHA,
             "medianoche_madrid": iso(MEDIANOCHE),
             "turnos": [{"posiciones": feed([v for v, _ in self.trenes]),
                         "retrasos": feed([t for _, t in self.trenes])}],
             "horario": {"fecha": FECHA, "generado": "2026-12-18T03:12:00+01:00",
                         "fuente": "Renfe · Horarios cercanías (GTFS) · sintético evaluator6", "viajes": self.viajes},
             "esperado": self.esperado}
        (DIR / f"{self.nombre}.json").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


INCO = {"nivel": "desconocido", "incoherente": True, "en_llegadas": False}
CTRL7 = {"nivel": "leve", "incoherente": False, "texto": "+7 min", "en_llegadas": True}


def ac037():
    c = Caso("ac037", "Viaje terminado (06:52–08:11) con llegada prevista 14:13; viaje terminado con estimado "
                      "<240 (solo BR-038); control +7 estimado.")
    i = c.tren("R2", "28470", 0, hms(7, 58), hms(14, 13), {OTRAS[0]: hms(6, 52), OTRAS[1]: hms(8, 11)},
               esperado={**INCO, "regla": "AC-037 literal (BR-038 y BR-039)", "prohibido": "+375 min"})
    assert i["estimado_min"] == 375 and i["llegada_menos_ultima_min"] == 362
    i = c.tren("R4", "28612", 1, hms(11, 0), hms(14, 20), {OTRAS[2]: hms(11, 40)},
               esperado={**INCO, "regla": "solo BR-038 (estimado 200 ≤ 240, llegada 160 min tras la última)",
                         "prohibido": "+200 min"})
    assert i["estimado_min"] == 200 and i["llegada_menos_ultima_min"] == 160
    i = c.tren("R1", "25870", 2, hms(14, 5), hms(14, 12), {OTRAS[3]: hms(14, 30)}, esperado=CTRL7)
    assert i["estimado_min"] == 7
    c.guardar(literal="28470", aislado="28612", control="25870", total_retrasos="1", mediana="7",
              incoherentes=2, texto_ficha="dato incoherente del feed")


def ac038():
    c = Caso("ac038", "Viaje en curso (última 15:30) con llegada prevista 100 min tarde: grave y en llegadas.")
    i = c.tren("R3", "15301", 4, hms(12, 40), hms(14, 20), {OTRAS[4]: hms(15, 30)},
               esperado={"nivel": "grave", "incoherente": False, "texto": "+100 min", "en_llegadas": True})
    assert i["estimado_min"] == 100 and i["llegada_menos_ultima_min"] == -70
    c.guardar(tren="15301", total_retrasos="1", mediana="100", incoherentes=0)


def ac039():
    c = Caso("ac039", "Tope absoluto: estimado +250 (llegada 80 min tras la última), publicado delay 15000 s, "
                      "adelanto estimado de 35 min; control +7.")
    i = c.tren("R1", "25602", 0, hms(10, 10), hms(14, 20), {OTRAS[0]: hms(13, 0)},
               esperado={**INCO, "regla": "BR-039 estimado > 240", "prohibido": "+250 min"})
    assert i["estimado_min"] == 250 and i["llegada_menos_ultima_min"] == 80
    i = c.tren("R3", "15644", 1, hms(10, 12), hms(14, 22), {OTRAS[1]: hms(13, 30)}, delay=15000,
               esperado={**INCO, "regla": "BR-039 publicado > 240", "prohibido": "+250 min"})
    assert i["publicado_min"] == 250 and i["llegada_menos_ultima_min"] == 52
    i = c.tren("R4", "28711", 3, hms(14, 55), hms(14, 20), {OTRAS[3]: hms(15, 20)},
               esperado={**INCO, "regla": "BR-039 adelanto > 30", "prohibido": "35 min adelantado"})
    assert i["estimado_min"] == -35
    c.tren("R1", "25870", 2, hms(14, 5), hms(14, 12), {OTRAS[2]: hms(14, 30)}, esperado=CTRL7)
    c.guardar(control="25870", total_retrasos="1", mediana="7", incoherentes=3, texto_ficha="dato incoherente del feed")


def ac039_limites():
    c = Caso("ac039_limites", "Límites coherentes: estimado +240 exacto y adelanto de 30 min exacto (BR-039 dice "
                              "«mayor de»).")
    i = c.tren("R2", "28802", 0, hms(10, 20), hms(14, 20), {OTRAS[0]: hms(13, 0)},
               esperado={"nivel": "grave", "incoherente": False, "texto": "+240 min", "en_llegadas": True})
    assert i["estimado_min"] == 240 and i["llegada_menos_ultima_min"] == 80
    i = c.tren("R1", "25904", 4, hms(14, 50), hms(14, 20), {OTRAS[4]: hms(15, 10)},
               esperado={"nivel": "normal", "incoherente": False, "texto": "30 min adelantado", "en_llegadas": False})
    assert i["estimado_min"] == -30
    c.guardar(total_retrasos="1", incoherentes=0)


if __name__ == "__main__":
    for f in (ac037, ac038, ac039, ac039_limites):
        f()
    print("casos generados en", DIR)
