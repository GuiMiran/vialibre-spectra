"""Genera los casos reservados del evaluador AG-002 (datos sintéticos propios).

Ejecutar:  python reserved/generar.py   (reescribe los .json de este directorio)

Convenciones
- T0 = 2027-03-08T09:00:00.000Z es el instante en que la prueba congela el reloj
  del navegador (page.clock.install + pause_at) antes de abrir la página.
- La k-ésima respuesta de /api/estado (k = 0, 1, 2...) se sirve en T0 + 20·k s,
  porque las pruebas avanzan el reloj en turnos exactos de 20 s.
- Números de tren y códigos de estación son cadenas (se conservan ceros).
- Un elemento de "estados" con la clave "__status" se sirve como error HTTP.
"""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

DIR = Path(__file__).parent
T0 = datetime(2027, 3, 8, 9, 0, 0, tzinfo=timezone.utc)
T0_MS = int(T0.timestamp() * 1000)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z"


def t(seg):
    return T0 + timedelta(seconds=seg)


EST = {
    "17000": {"n": "Madrid Sintética Central", "prov": "Madrid", "x": 470, "y": 430},
    "27100": {"n": "Girona Pirineu", "prov": "Girona", "x": 870, "y": 190},
    "27200": {"n": "Barcelona Nord Sintètica", "prov": "Barcelona", "x": 830, "y": 260},
    "37000": {"n": "Valladolid Campo Sintético", "prov": "Valladolid", "x": 400, "y": 300},
    "51000": {"n": "Sevilla Sintética", "prov": "Sevilla", "x": 320, "y": 710},
    "88888": {"n": "Apeadero sin provincia", "x": 610, "y": 610},
}

BASE = {
    "land": {
        "esp": "M123,147 L857,93 L941,303 L897,623 L703,797 L303,817 L143,643 L93,383 Z",
        "fra": "M503,-37 L977,-43 L957,77 L563,73 Z",
        "and": "M613,71 L637,71 L637,97 L613,97 Z",
        "mar": "M183,837 L317,843 L297,897 L173,887 Z",
        "prt": "M41,203 L107,197 L117,637 L33,647 Z",
    },
    "corr": [[[203, 297], [477, 423], [817, 263]], [[477, 423], [467, 757]]],
    "principales": [
        {"n": "Puerto Alba", "x": 470, "y": 430},
        {"n": "Villa Norte", "x": 830, "y": 260},
        {"n": "Costa Brava Sintética", "x": 870, "y": 190},
    ],
}

RED = {
    "r1": [[211, 333, 377, 444], [377, 444, 555, 222]],
    "r2": [[522, 611, 688, 155], [688, 155, 744, 288], [744, 288, 801, 377]],
}


def tren(n, p, x, y, ret, des="17000", **kw):
    d = {"n": n, "p": p, "x": x, "y": y, "ret": ret, "ori": "51000", "des": des,
         "ant": "51000", "sig": "17000", "lleg": "12:30", "kmh": 120, "acc": 0}
    d.update(kw)
    return d


def estado(k, trenes, red="r1", edad=10, ok=True, flota=None, generado=True, hora="auto"):
    """Instantánea servida en la consulta k (instante T0 + 20k s)."""
    ahora = t(20 * k)
    e = {
        "trenes": trenes,
        "est": EST,
        "fuentes": {"renfe": {"ok": ok}},
        "red": red,
        "flotaHora": iso(flota if flota else ahora - timedelta(seconds=edad)),
        "sinPosicion": 2,
    }
    if hora == "auto":
        e["fuentes"]["renfe"]["hora"] = iso(ahora - timedelta(seconds=edad))
    elif hora is not None:
        e["fuentes"]["renfe"]["hora"] = hora
    if generado:
        e["generado"] = iso(ahora)
    return e


def caso(nombre, ac, descripcion, estados, esperado, **extra):
    d = {"ac": ac, "descripcion": descripcion, "t0": iso(T0), "t0_ms": T0_MS,
         "estados": estados, "esperado": esperado}
    d.update(extra)
    (DIR / f"{nombre}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    (DIR / "comun.json").write_text(json.dumps({"base": BASE, "red": RED}, ensure_ascii=False, indent=1), encoding="utf-8")

    dos = [tren("01001", 2, 300, 300, 6), tren("01002", 11, 600, 500, 1)]
    caso("ac001", "AC-001", "Base válida; estado r1, r1, r2 en T0, T0+20 s, T0+40 s",
         [estado(0, dos, "r1"), estado(1, dos, "r1"), estado(2, dos, "r2")],
         {"peticiones_red": 2, "segmento_r1": RED["r1"][0], "segmentos_r2": RED["r2"],
          "land": BASE["land"]})

    caso("ac002", "AC-002", "Una instantánea fresca repetida; se cuentan consultas",
         [estado(0, dos), estado(1, dos), estado(2, dos), estado(3, dos), estado(4, dos)],
         {"turno_visible": 1, "turnos_ocultos": 0, "al_volver": ">=1"})

    ac3 = [
        tren("02215", 2, 700, 250, 15, des="27100"),   # AVE a Girona +15
        tren("02208", 2, 500, 420, 8, des="17000"),    # AVE a Madrid +8
        tren("11220", 11, 760, 230, 20, des="27100"),  # Alvia a Girona +20
        tren("99930", 77, 650, 350, 30, des="27100"),  # producto desconocido +30
    ]
    caso("ac003", "AC-003", "AVE→Girona +15, AVE→Madrid +8, Alvia→Girona +20, desconocido(p=77) +30",
         [estado(0, ac3)],
         {"filas": ["02215"], "marcadores": ["02208", "02215"], "total_retrasos": 2,
          "total_mapa": 2, "tipos_activos": ["ave"], "zona": "cat"})

    rets = [("04102", -2), ("04100", 0), ("04104", 4), ("04105", 5), ("04114", 14), ("04115", 15)]
    ac4 = [tren(n, 2, 200 + 80 * i, 400, r) for i, (n, r) in enumerate(rets)]
    caso("ac004", "AC-004", "Trenes AVE visibles con retrasos -2, 0, 4, 5, 14, 15",
         [estado(0, ac4)],
         {"niveles": {"04102": "normal", "04100": "normal", "04104": "normal",
                      "04105": "leve", "04114": "leve", "04115": "grave"},
          "filas": ["04115", "04114", "04105"]})

    ac5 = [
        tren("05155", 2, 610, 330, 15, des="27100", ori="17000", ant="17000", sig="27200",
             lleg="23:55", kmh=3),
        tren("05006", 2, 250, 650, 6),
    ]
    caso("ac005", "AC-005", "Tren 05155 con llegada 23:55, retraso 15 y velocidad 3 km/h",
         [estado(0, ac5)],
         {"tren": "05155", "centro": [610, 330], "textos": ["23:55", "00:10", "Parado"]})

    ac6 = [tren("06001", 2, 400, 400, 7)]
    h1 = t(-180)
    h2 = t(20 - 181)
    caso("ac006", "AC-006",
         "Fuente ok; hora = T0-180 s (edad 180 s en T0); siguiente consulta en T0+20 s con hora = T0-161 s (edad 181 s). Sin 'generado'.",
         [estado(0, ac6, generado=False, hora=iso(h1), flota=t(-200)),
          estado(1, ac6, generado=False, hora=iso(h2), flota=t(-95))],
         {"vista1": {"contiene": ["En vivo", "08:56"], "edad_s": 180},
          "vista2": {"contiene": ["Últimos datos", "08:58"], "no_contiene": ["En vivo"], "edad_s": 181}})
    caso("ac006b", "AC-006",
         "Carga independiente: fuente ok, hora = T0-181 s (edad 181 s en T0). Sin 'generado'.",
         [estado(0, ac6, generado=False, hora=iso(t(-181)), flota=t(-200))],
         {"vista": {"contiene": ["Últimos datos", "08:56"], "no_contiene": ["En vivo"], "edad_s": 181}})

    ac7 = [
        tren("07001", 2, 400, 250, 0, ts=T0_MS + 1000, vx=2, vy=0),    # dt = -1 s  → 0
        tren("07010", 2, 400, 250, 0, ts=T0_MS - 10000, vx=2, vy=0),   # dt = 10 s
        tren("07061", 2, 400, 250, 0, ts=T0_MS - 61000, vx=2, vy=0),   # dt = 61 s  → 60
    ]
    caso("ac007", "AC-007",
         "x=400, y=250, vx=2, vy=0; ts tal que dt = -1 s, +10 s, +61 s respecto de T0; generado = T0 (desfase 0)",
         [estado(0, ac7)],
         {"x": {"07001": 400, "07010": 420, "07061": 520},
          "x_movimiento_reducido": {"07001": 400, "07010": 400, "07061": 400},
          "y": 250, "tolerancia": 1.0})

    caso("ac008", "AC-008", "Instantánea fresca simple; almacenamiento vacío",
         [estado(0, dos)], {"visita1": "aviso visible", "visita2": "aviso oculto"})

    s1 = [tren("09001", 2, 300, 300, 9), tren("09002", 2, 500, 500, 3)]
    s3 = [tren("09001", 2, 320, 310, 9), tren("09002", 2, 520, 480, 3)]
    caso("ac009", "AC-009", "Instantánea válida (T0), HTTP 503 (T0+20 s), instantánea fresca con posiciones nuevas (T0+40 s)",
         [estado(0, s1), {"__status": 503}, estado(2, s3)],
         {"tras_503": {"09001": [300, 300], "09002": [500, 500], "aviso": "visible"},
          "tras_recuperacion": {"09001": [320, 310], "09002": [520, 480], "aviso": "oculto", "cabecera": "En vivo"}})

    trece = [tren(f"10{i:03d}", 2, 150 + 50 * i, 200 + 25 * i, 5 + i) for i in range(13)]
    caso("ac010", "AC-010", "13 llegadas retrasadas (5..17 min), todas con destino Madrid",
         [estado(0, trece)], {"filas_760": 6, "filas_1280": 12, "filas_expandido": 13})
    caso("ac010b", "AC-010", "Instantánea separada con dos trenes AVE de retraso 0 y 10",
         [estado(0, [tren("10900", 2, 300, 300, 0), tren("10910", 2, 600, 300, 10)])],
         {"mediana": "10"})


if __name__ == "__main__":
    main()
