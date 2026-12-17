"""Genera los casos reservados de la fase 2 (AC-012..AC-016). Datos sintéticos propios.

Ejecutar:  python reserved/generar.py   (reescribe los .json de este directorio)

Convenciones (mismas que la fase 1)
- T0 = 2027-03-08T09:00:00.000Z: la prueba congela el reloj del navegador en T0.
- La k-ésima respuesta de /api/estado (k = 0, 1, 2...) se sirve en T0 + 20·k s
  y lleva `generado` = T0 + 20·k s (desfase 0) y fuente fresca (edad 10 s).
- Números de tren y códigos de estación son cadenas.
- `ts` de cada tren en epoch ms. Unidades del plano: las de x, y.
"""
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

DIR = Path(__file__).parent
T0 = datetime(2027, 3, 8, 9, 0, 0, tzinfo=timezone.utc)
T0_MS = int(T0.timestamp() * 1000)
S = 1000  # ms


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z"


def gen_ms(k):
    return T0_MS + 20 * S * k


EST = {
    "17000": {"n": "Madrid Sintética Central", "prov": "Madrid", "x": 470, "y": 430},
    "27100": {"n": "Girona Pirineu", "prov": "Girona", "x": 870, "y": 190},
    "37000": {"n": "Valladolid Campo Sintético", "prov": "Valladolid", "x": 400, "y": 300},
    "41000": {"n": "Córdoba Sintética", "prov": "Córdoba", "x": 300, "y": 600},
    "51000": {"n": "Sevilla Sintética", "prov": "Sevilla", "x": 320, "y": 710},
    "88888": {"n": "Apeadero sin provincia", "x": 610, "y": 610},
}

# Producto -> p (BR-004)
AVE, AVLO, AVANT, ALVIA, LD, MD, DESCONOCIDO = 2, 28, 3, 11, 10, 14, 77
TIPOS_CONOCIDOS = {2, 25, 28, 3, 11, 10, 13, 4, 5, 7, 8, 9, 24, 14, 15, 16, 18, 19, 20}


def tren(n, p, x, y, ret, ts, kmh, des="17000", **kw):
    d = {"n": n, "p": p, "x": x, "y": y, "ret": ret, "ts": ts, "kmh": kmh,
         "ori": "51000", "des": des, "ant": "51000", "sig": "17000", "lleg": "12:30", "acc": 0}
    d.update(kw)
    return d


def estado(k, trenes):
    g = T0 + timedelta(seconds=20 * k)
    return {"trenes": trenes, "est": EST,
            "fuentes": {"renfe": {"ok": True, "hora": iso(g - timedelta(seconds=10))}},
            "red": "r1", "flotaHora": iso(g - timedelta(seconds=10)), "generado": iso(g), "sinPosicion": 0}


# ---------------------------------------------------------------- trenes por instantánea k

# A: parado a 40 u de la estación más cercana (Córdoba Sintética, 300,600).
#    ts = t, t+150, t+310, t+460, t+610 con kmh 0; luego t+760 con kmh 60 (condición desaparece).
A_N, A_XY = "31012", (340, 600)
T_A = T0_MS - 800 * S
A_TS = [T_A, T_A + 150 * S, T_A + 310 * S, T_A + 460 * S, T_A + 610 * S, T_A + 760 * S]
# B: igual pero a 10 u de Valladolid Campo Sintético (400,300).
B_N, B_XY = "31003", (410, 300)


def tren_a(k, ret=12):
    if k < 5:
        return tren(A_N, AVE, *A_XY, ret, A_TS[k], 0, des="17000")
    if k == 5:
        return tren(A_N, AVE, *A_XY, ret, A_TS[5], 60, des="17000")
    ts = gen_ms(k) - 5 * S
    return tren(A_N, AVE, A_XY[0] + (ts - A_TS[5]) / S * 1.0, A_XY[1], ret, ts, 60, des="17000")


def tren_b(k, ret=3):
    if k < 5:
        return tren(B_N, ALVIA, *B_XY, ret, A_TS[k], 0, des="17000")
    if k == 5:
        return tren(B_N, ALVIA, *B_XY, ret, A_TS[5], 60, des="17000")
    ts = gen_ms(k) - 5 * S
    return tren(B_N, ALVIA, B_XY[0], B_XY[1] + (ts - A_TS[5]) / S * 1.0, ret, ts, 60, des="17000")


# C: salto incoherente x=100 -> x=400 (y=150) con ts separados 20 s (15 u/s); después 1 u/s.
C_N = "32020"


def tren_c(k, ret=20):
    ts = gen_ms(k) - 5 * S
    x = 100 if k == 0 else 400 + (k - 1) * 20
    return tren(C_N, AVANT, x, 150, ret, ts, 120, des="27100")


# D: mismo ts (= T0) y kmh 120 en todas las instantáneas; en k=16 lleva 320 s de reloj del servidor.
D_N = "33007"


def tren_d(k, ret=7):
    return tren(D_N, MD, 600, 400, ret, T0_MS, 120, des="51000")


def normal(n, p, x0, y0, ret, des="17000"):
    def f(k):
        ts = gen_ms(k) - 5 * S
        return tren(n, p, x0 + 20 * k, y0, ret, ts, 150, des=des)
    return f


E = normal("34030", AVE, 150, 250, 30, des="27100")
F = normal("39040", DESCONOCIDO, 150, 350, 40)
G = normal("34005", AVLO, 150, 450, 5, des="88888")
H = normal("34097", LD, 150, 520, -3)
I = normal("34000", AVE, 150, 800, 0)


# ---------------------------------------------------------------- reglas BR-002..BR-004, BR-009

def esperado_lista(trenes):
    act = [t for t in trenes if t["p"] in TIPOS_CONOCIDOS]
    filas = sorted((t for t in act if t["ret"] >= 5), key=lambda t: -t["ret"])
    v = sorted(max(0, t["ret"]) for t in act)
    med = v[len(v) // 2] if v else 0
    return {"filas": [t["n"] for t in filas][:12], "filas_ret": [t["ret"] for t in filas][:12],
            "marcadores": sorted(t["n"] for t in act), "total_mapa": str(len(act)),
            "total_retrasos": str(len(filas)), "mediana": str(med)}


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def caso(nombre, ac, descripcion, estados, esperado, **extra):
    d = {"ac": ac, "descripcion": descripcion, "t0": iso(T0), "t0_ms": T0_MS,
         "estados": estados, "esperado": esperado}
    d.update(extra)
    (DIR / f"{nombre}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    # comprobaciones de diseño de los datos
    cerc_a = min(EST.values(), key=lambda e: dist(A_XY, (e["x"], e["y"])))
    assert cerc_a["n"] == "Córdoba Sintética" and dist(A_XY, (300, 600)) == 40
    assert min(dist(B_XY, (e["x"], e["y"])) for e in EST.values()) == 10
    assert (A_TS[2] - A_TS[0]) == 310 * S

    # AC-012 / AC-014: A, B y dos trenes normales; 6 instantáneas (k=0..5)
    s12 = [estado(k, [tren_a(k), tren_b(k), E(k), F(k)]) for k in range(6)]
    caso("ac012_014", "AC-012, AC-014",
         "A (31012) kmh 0 a 40 u de Córdoba Sintética con ts t, t+150, t+310 (k=0..2), t+460, t+610 (k=3,4) "
         "y kmh 60 en t+760 (k=5); B (31003) igual a 10 u de Valladolid Campo Sintético; 34030 y 39040 normales.",
         s12,
         {"ac012": {"tras_k": 2, "aviso": {"tipo": "parado", "tren": A_N, "evidencias": 3,
                                           "estacion_cercana": cerc_a["n"]}, "sin_aviso": [B_N]},
          "ac014": {"tras_k4": {"tren": A_N, "avisos_parado": 1, "evidencias": 5, "estado": "abierto"},
                    "tras_k5": {"tren": A_N, "avisos_parado": 1, "evidencias": 5, "estado": "resuelto"}}})

    # AC-015: mismo arranque; aviso abierto tras k=2. Tras recargar se repite la última instantánea.
    caso("ac015", "AC-015", "Instantáneas k=0..2 de ac012_014 (aviso parado abierto para 31012); "
         "las consultas posteriores repiten k=2.", s12[:3],
         {"tren": A_N, "operador": "Guardia A", "nota": "Parada técnica prevista", "estado": "descartado"})

    # AC-013: C salta en k=0->1; D congelado k=0..16 (320 s de reloj del servidor en k=16)
    s13 = [estado(k, [tren_c(k), tren_d(k), E(k)]) for k in range(17)]
    caso("ac013", "AC-013",
         "C (32020) pasa de x=100 a x=400 con ts separados 20 s (k=0->1); D (33007) con ts = T0 y kmh 120 "
         "en k=0..16 (generado T0..T0+320 s).", s13,
         {"salto": {"tren": C_N, "tras_k": 1}, "congelado": {"tren": D_N, "tras_k": 16, "segundos": 320}})

    # AC-016: escenario integral con los avisos de AC-012..AC-015
    s16 = [estado(k, [tren_a(k), tren_b(k), tren_c(k), tren_d(k), E(k), F(k), G(k), H(k), I(k)])
           for k in range(17)]
    esp = esperado_lista(s16[-1]["trenes"])
    assert esp == esperado_lista(s16[0]["trenes"])
    caso("ac016", "AC-016",
         "A parado (k=0..4) y resuelto (k=5); B parado junto a estación; C salto (k=0->1); D congelado (k=16); "
         "34030 AVE +30, 39040 desconocido +40, 34005 Avlo +5, 34097 LD -3, 34000 AVE 0. Revisión: "
         "descartar el aviso congelado de D como «Guardia A» con nota «Parada técnica prevista».",
         s16,
         {"lista_y_totales": esp, "tipos_aviso": {"parado": A_N, "salto": C_N, "congelado": D_N},
          "revision": {"tren": D_N, "decision": "descartado", "operador": "Guardia A",
                       "nota": "Parada técnica prevista"},
          "prohibidas": ["accidente", "emergencia"]})


if __name__ == "__main__":
    main()
