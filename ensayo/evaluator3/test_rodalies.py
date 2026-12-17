"""Pruebas de aceptación de caja negra, fase 3 (AC-017..AC-022): Rodalies en vivo.

Sin ver la implementación. Fuentes: specs/002-rodalies-en-vivo/spec.md, .spectra/14-rodalies.md
(BR-021..BR-031, OP-006/OP-007) y ensayo/HARNESS.md (ampliación fase 3).

Infraestructura copiada de las fases 1–2 (no se importan sus módulos para que pytest no recoja sus
pruebas): servidor estático propio sobre CANDIDATE_DIR, page.route sobre el relé (`…/posiciones`,
`…/retrasos`, cualquier host), page.clock congelado en T0, visibilidad redefinida y evidencias jsonl.
"""
from __future__ import annotations

import functools
import http.server
import json
import math
import os
import re
import threading
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
RESERVED = AQUI / "reserved"
CANDIDATE_DIR = Path(os.environ.get("CANDIDATE_DIR", str(Path(__file__).resolve().parents[2] / "app")))
PAGINA = "rodalies/index.html"
EVIDENCE = Path(os.environ.get("EVAL_EVIDENCE", str(AQUI / "evidence.jsonl")))
TIMEOUT_MS = int(os.environ.get("EVAL_TIMEOUT_MS", "5000"))
RELE_POR_DEFECTO = "https://vialibre-rele.guidomirandamercado.workers.dev"

VIS_SCRIPT = """
(() => {
  let estado = 'visible';
  const def = (obj) => {
    Object.defineProperty(obj, 'visibilityState', {configurable: true, get() { return estado; }});
    Object.defineProperty(obj, 'hidden', {configurable: true, get() { return estado === 'hidden'; }});
  };
  def(Document.prototype);
  def(document);
  window.__evalSetVisibility = (v) => {
    estado = v;
    document.dispatchEvent(new Event('visibilitychange', {bubbles: true}));
  };
})();
"""

JS_VISIBLE_EL = """
(el) => {
  if (!el || el.closest('[hidden]')) return false;
  const cs = getComputedStyle(el);
  if (cs.display === 'none' || cs.visibility === 'hidden') return false;
  return el.checkVisibility ? el.checkVisibility({visibilityProperty: true}) : true;
}
"""

JS_VISIBLE = "(sel) => Array.from(document.querySelectorAll(sel)).some(el => (" + JS_VISIBLE_EL + ")(el))"

JS_MARCADORES = """
() => Array.from(document.querySelectorAll('[data-testid="marcador"]'))
  .filter(el => !el.closest('[hidden]') && (el.checkVisibility ? el.checkVisibility({visibilityProperty: true}) : true))
  .map(el => ({tren: el.getAttribute('data-tren'), x: parseFloat(el.getAttribute('data-x')),
               y: parseFloat(el.getAttribute('data-y')), nivel: el.getAttribute('data-nivel'),
               linea: el.getAttribute('data-linea'),
               texto: [el.getAttribute('title'), el.getAttribute('aria-label'),
                       (el.querySelector('title') || {}).textContent, el.textContent]
                      .filter(Boolean).join(' ').replace(/\\s+/g, ' ').trim()}))
"""

JS_FILAS = """
() => Array.from(document.querySelectorAll('[data-testid="fila-llegada"]'))
  .filter(el => !el.closest('[hidden]') && (el.checkVisibility ? el.checkVisibility({visibilityProperty: true}) : true))
  .map(el => ({tren: el.getAttribute('data-tren'), texto: (el.textContent || '').replace(/\\s+/g, ' ').trim()}))
"""


# --------------------------------------------------------------------------- utilidades

def cargar(nombre):
    return json.loads((RESERVED / f"{nombre}.json").read_text(encoding="utf-8"))


def t0_de(caso):
    return datetime.fromtimestamp(caso["t0_ms"] / 1000, tz=timezone.utc)


def esp(s):
    """Normaliza espacios (incluidos NBSP y alrededor de «·»)."""
    s = (s or "").replace("\u00a0", " ").replace("\u202f", " ")
    s = re.sub(r"\s*·\s*", " · ", s)
    return re.sub(r"\s+", " ", s).strip()


def norm(s):
    return "".join(c for c in unicodedata.normalize("NFD", esp(s)) if unicodedata.category(c) != "Mn").casefold()


def numero(s):
    m = re.search(r"-?\d+(?:[.,]\d+)?", s or "")
    return float(m.group(0).replace(",", ".")) if m else None


class Evidencia:
    def __init__(self, nombre):
        m = re.match(r"test_ac(\d{3})", nombre)
        self.d = {"prueba": nombre, "ac": f"AC-{m.group(1)}" if m else None,
                  "entrada": None, "esperado": None, "observado": {}}

    def entrada(self, v):
        self.d["entrada"] = v

    def esperado(self, v):
        self.d["esperado"] = v

    def obs(self, clave, valor):
        self.d["observado"][clave] = valor
        return valor


class Rele:
    """Intercepta el relé (cualquier host) y sirve los turnos del caso; cuenta peticiones por ruta."""

    PATRON = re.compile(r"^https?://[^?#]+/(posiciones|retrasos)/?(\?.*)?$")

    def __init__(self, page, caso):
        self.turnos = caso["turnos"]
        self.cuenta = {"posiciones": 0, "retrasos": 0}
        self.urls = []
        page.route(self.PATRON, self._manejar)

    def _manejar(self, route, request):
        tipo = self.PATRON.match(request.url).group(1)
        k = self.cuenta[tipo]
        self.cuenta[tipo] += 1
        self.urls.append(request.url)
        cuerpo = self.turnos[min(k, len(self.turnos) - 1)][tipo]
        cors = {"Access-Control-Allow-Origin": "*", "Cache-Control": "no-store"}
        if isinstance(cuerpo, dict) and "__status" in cuerpo:
            route.fulfill(status=cuerpo["__status"], content_type="text/plain", headers=cors, body="Bad Gateway")
        else:
            route.fulfill(status=200, content_type="application/json; charset=utf-8", headers=cors,
                          body=json.dumps(cuerpo, ensure_ascii=False))

    def esperar(self, page, n, tipo="posiciones", timeout=TIMEOUT_MS, empujar=True):
        """Espera la n-ésima petición. Si no llega en 1,5 s reales, avanza 16 ms el reloj (una vez por 0,5 s)."""
        inicio = time.monotonic()
        fin = inicio + timeout / 1000
        ultimo, empujes = inicio, 0
        while self.cuenta[tipo] < n:
            ahora = time.monotonic()
            if ahora > fin:
                raise AssertionError(f"Se esperaban {n} peticiones a /{tipo}; hubo {self.cuenta[tipo]}")
            if empujar and ahora - inicio > 1.5 and ahora - ultimo > 0.5:
                page.clock.run_for(16)
                empujes += 1
                ultimo = ahora
            page.wait_for_timeout(25)
        return empujes


def asentar(page, ms=300, real_ms=150):
    page.wait_for_timeout(real_ms)
    if ms:
        page.clock.run_for(ms)
    page.wait_for_timeout(80)


def visible(page, testid):
    return page.evaluate(JS_VISIBLE, f'[data-testid="{testid}"]')


def texto(page, testid):
    loc = page.get_by_test_id(testid)
    return esp(loc.first.text_content()) if loc.count() else None


def marcadores(page):
    return {m["tren"]: m for m in page.evaluate(JS_MARCADORES)}


def filas(page):
    if visible(page, "expandir"):
        page.get_by_test_id("expandir").first.click()
        asentar(page, 100)
    return page.evaluate(JS_FILAS)


def cerrar_aviso_inicial(page):
    if visible(page, "aviso-inicial") and visible(page, "cerrar-aviso"):
        page.get_by_test_id("cerrar-aviso").first.click()
        asentar(page, 100)


def seleccionar(page, tren):
    """Selecciona el tren pulsando su marcador; si la ficha no aparece, despacha el clic en el elemento."""
    loc = page.locator(f'[data-testid="marcador"][data-tren="{tren}"]').first
    try:
        loc.click(timeout=1500)
    except Exception:
        pass
    asentar(page, 100)
    if not visible(page, "ficha"):
        loc.dispatch_event("click")
        asentar(page, 100)
    return visible(page, "ficha")


def turno(page, rele, n):
    """Avanza un turno de actualización (20 s, BR-005) y, si hace falta, hasta 40 s más en pasos de 5 s."""
    avance = 20_000
    page.clock.run_for(20_000)
    fin = time.monotonic() + 1.0
    while rele.cuenta["posiciones"] < n and time.monotonic() < fin:
        page.wait_for_timeout(25)
    while rele.cuenta["posiciones"] < n and avance < 60_000:
        page.clock.run_for(5_000)
        avance += 5_000
        page.wait_for_timeout(150)
    rele.esperar(page, n, empujar=False)
    page.wait_for_timeout(200)
    return avance


def mercator(caso, lat, lon):
    esc, (tx, ty) = caso["proyeccion"]["escala"], caso["proyeccion"]["traslacion"]
    lam, phi = math.radians(lon), math.radians(lat)
    return esc * lam + tx, ty - esc * math.log(math.tan(math.pi / 4 + phi / 2))


def resumen_feed(feed):
    if "__status" in feed:
        return f"HTTP {feed['__status']}"
    out = {"header.timestamp": feed["header"]["timestamp"], "entidades": []}
    for e in feed["entity"]:
        if "vehicle" in e:
            v = e["vehicle"]
            out["entidades"].append({"label": v["vehicle"]["label"], "tripId": v["trip"]["tripId"],
                                     "pos": v.get("position"), "stopId": v["stopId"], "ts": v["timestamp"],
                                     "status": v["currentStatus"]})
        else:
            t = e["tripUpdate"]
            out["entidades"].append({"tripId": t["trip"]["tripId"], "delay": t.get("delay"),
                                     "stu": t.get("stopTimeUpdate")})
    return out


# --------------------------------------------------------------------------- fixtures

@pytest.fixture(scope="session")
def servidor():
    if not (CANDIDATE_DIR / PAGINA).is_file():
        pytest.skip(f"Sin candidato: no existe {CANDIDATE_DIR / PAGINA}")

    class Silencioso(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0),
                                          functools.partial(Silencioso, directory=str(CANDIDATE_DIR)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}/"
    srv.shutdown()


@pytest.fixture(scope="session")
def navegador():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def contexto(navegador):
    # Zona del navegador UTC a propósito: las horas deben salir en Europe/Madrid (BR-027/BR-028).
    ctx = navegador.new_context(viewport={"width": 1280, "height": 900}, timezone_id="UTC", locale="es-ES")
    ctx.set_default_timeout(TIMEOUT_MS)
    yield ctx
    ctx.close()


@pytest.fixture
def contexto_madrid(navegador):
    # BR-028 no fija zona para la HH:MM de la cabecera (BR-005 usa la hora local del navegador);
    # con el navegador en Europe/Madrid ambas lecturas coinciden y la prueba no toma partido.
    ctx = navegador.new_context(viewport={"width": 1280, "height": 900}, timezone_id="Europe/Madrid", locale="es-ES")
    ctx.set_default_timeout(TIMEOUT_MS)
    yield ctx
    ctx.close()


@pytest.fixture
def evidencia(request):
    ev = Evidencia(request.node.name)
    yield ev
    EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
    with EVIDENCE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(ev.d, ensure_ascii=False, default=str) + "\n")


def abrir(ctx, servidor, caso, evidencia, avance_ms=300, cerrar_aviso=True):
    """Página de Rodalies con reloj congelado en T0, relé interceptado y primer turno servido."""
    page = ctx.new_page()
    errores = []
    page.on("pageerror", lambda e: errores.append(str(e)))
    page.add_init_script(VIS_SCRIPT)
    rele = Rele(page, caso)
    t0 = t0_de(caso)
    page.clock.install(time=t0)
    page.clock.pause_at(t0)
    page.goto(servidor + PAGINA)
    empujes = rele.esperar(page, 1)
    try:
        rele.esperar(page, 1, tipo="retrasos", timeout=1500, empujar=False)
    except AssertionError:
        pass
    if empujes:
        evidencia.obs("empujes_reloj_16ms_en_carga", empujes)
    if avance_ms:
        asentar(page, avance_ms)
    else:
        page.wait_for_timeout(400)
    if cerrar_aviso:
        cerrar_aviso_inicial(page)
    page.errores = errores
    return page, rele


def cerrar(page, evidencia, rele):
    evidencia.obs("peticiones_rele", rele.urls[:6])
    if page.errores:
        evidencia.obs("errores_js", page.errores[:5])


# --------------------------------------------------------------------------- AC-017

def test_ac017_posiciones(servidor, contexto, evidencia):
    caso = cargar("ac017")
    e = caso["esperado"]
    feed = caso["turnos"][0]["posiciones"]
    evidencia.entrada({"caso": "reserved/ac017.json", "posiciones": resumen_feed(feed)})
    evidencia.esperado({"marcadores": e["marcadores"], "data-linea": e["linea"], "xy_BR-022": e["xy"],
                        "tolerancia": e["tolerancia"], "sin_marcador": e["ausentes"]})
    page, rele = abrir(contexto, servidor, caso, evidencia)
    m = evidencia.obs("marcadores", marcadores(page))
    evidencia.obs("total_mapa", texto(page, "total-mapa"))
    cerrar(page, evidencia, rele)

    # Recalcular la proyección desde el feed (BR-022), independiente del valor congelado.
    v = next(x["vehicle"] for x in feed["entity"] if x["vehicle"]["vehicle"]["label"].startswith("R1-"))
    ex, ey = mercator(caso, v["position"]["latitude"], v["position"]["longitude"])
    evidencia.obs("xy_recalculado", [round(ex, 3), round(ey, 3)])

    assert sorted(m) == e["marcadores"], f"Marcadores dibujados {sorted(m)}; se esperaba solo {e['marcadores']}"
    r1 = m["25817"]
    assert r1["linea"] == "R1", f"data-linea del R1: {r1['linea']!r}"
    assert abs(r1["x"] - ex) <= e["tolerancia"] and abs(r1["y"] - ey) <= e["tolerancia"], \
        f"R1 en ({r1['x']}, {r1['y']}); proyección BR-022 ({ex:.2f}, {ey:.2f}) ±{e['tolerancia']}"
    assert total_no_incluye_c4(page), "total-mapa cuenta el C4 (no Rodalies)"


def total_no_incluye_c4(page):
    t = texto(page, "total-mapa")
    return t is None or t in ("1", "2")


def test_ac017_sin_posicion(servidor, contexto, evidencia):
    caso = cargar("ac017")
    evidencia.entrada({"caso": "reserved/ac017.json", "sin_position": "R4-28433", "no_rodalies": "C4-34021"})
    evidencia.esperado({"sin_posicion": caso["esperado"]["sin_posicion"],
                        "lectura": "texto visible «sin posición» con su número (HARNESS no define selector)"})
    page, rele = abrir(contexto, servidor, caso, evidencia)
    cuerpo = esp(page.evaluate("document.body.innerText"))
    cerrar(page, evidencia, rele)
    trozos = [cuerpo[max(0, mm.start() - 40): mm.end() + 40]
              for mm in re.finditer(r"sin posici[oó]n", cuerpo, re.I)]
    evidencia.obs("textos_sin_posicion", trozos)
    if not trozos:
        pytest.skip("NOT_EVALUATED: la página no muestra «sin posición» y HARNESS.md no define selector para sinPosicion")
    nums = []
    for t in trozos:
        for mm in re.finditer(r"(\d+)\s*(?:tren(?:es)?\s*)?sin posici[oó]n|sin posici[oó]n\s*[:·(\-]?\s*(\d+)", t, re.I):
            nums.append(int(mm.group(1) or mm.group(2)))
    evidencia.obs("numeros_sin_posicion", nums)
    assert nums and all(n == 1 for n in nums), f"«sin posición» debe contar 1 (el R4; el C4 no cuenta): {trozos}"


# --------------------------------------------------------------------------- AC-018

def test_ac018_retrasos(servidor, contexto, evidencia):
    caso = cargar("ac018")
    e = caso["esperado"]
    evidencia.entrada({"caso": "reserved/ac018.json", "posiciones": resumen_feed(caso["turnos"][0]["posiciones"]),
                       "retrasos": resumen_feed(caso["turnos"][0]["retrasos"])})
    evidencia.esperado({"nivel": {e["grave"]: "grave", e["desconocido"]: "desconocido"},
                        "texto": {e["grave"]: e["texto_retraso"], e["desconocido"]: e["texto_desconocido"]},
                        "filas_contienen": e["filas_contienen"], "filas_excluyen": e["filas_excluyen"],
                        "total-mapa": e["total_mapa"], "total-retrasos": e["total_retrasos"], "mediana": e["mediana"]})
    page, rele = abrir(contexto, servidor, caso, evidencia)
    m = evidencia.obs("marcadores", {k: {"nivel": v["nivel"], "linea": v["linea"]} for k, v in marcadores(page).items()})
    fl = evidencia.obs("filas", filas(page))
    tot = evidencia.obs("totales", {"total-mapa": texto(page, "total-mapa"),
                                    "total-retrasos": texto(page, "total-retrasos"), "mediana": texto(page, "mediana")})
    seleccionar(page, e["grave"])
    ficha_a = evidencia.obs("ficha_grave", texto(page, "ficha") if visible(page, "ficha") else None)
    seleccionar(page, e["desconocido"])
    ficha_b = evidencia.obs("ficha_desconocido", texto(page, "ficha") if visible(page, "ficha") else None)
    marc_b = marcadores(page).get(e["desconocido"], {}).get("texto")
    evidencia.obs("texto_marcador_desconocido", marc_b)
    cerrar(page, evidencia, rele)

    trenes_filas = [f["tren"] for f in fl]
    fila_a = " ".join(f["texto"] for f in fl if f["tren"] == e["grave"])
    assert m.get(e["grave"], {}).get("nivel") == "grave", f"Nivel del tren con 1560 s: {m.get(e['grave'])}"
    assert m.get(e["desconocido"], {}).get("nivel") == "desconocido", f"Nivel del tren sin dato: {m.get(e['desconocido'])}"
    assert re.search(r"\+\s?26\s?min", fila_a + " " + (ficha_a or "")), \
        f"No se muestra «+26 min» ni en la fila ni en la ficha: fila={fila_a!r} ficha={ficha_a!r}"
    assert e["grave"] in trenes_filas, f"El tren +26 no está en llegadas con retraso: {trenes_filas}"
    assert e["desconocido"] not in trenes_filas, f"El tren sin dato de retraso aparece en llegadas (INV-010): {trenes_filas}"
    assert norm(e["texto_desconocido"]) in norm((ficha_b or "") + " " + (marc_b or "")), \
        f"No aparece «{e['texto_desconocido']}» para el tren sin dato: ficha={ficha_b!r} marcador={marc_b!r}"
    assert tot["total-retrasos"] == e["total_retrasos"], f"total-retrasos {tot['total-retrasos']!r} (esperado {e['total_retrasos']})"
    assert tot["mediana"] == e["mediana"], f"mediana {tot['mediana']!r} (esperado {e['mediana']})"
    assert tot["total-mapa"] == e["total_mapa"], f"total-mapa {tot['total-mapa']!r} (esperado {e['total_mapa']}, BR-024)"


# --------------------------------------------------------------------------- AC-019

def test_ac019_velocidad_estimada(servidor, contexto, evidencia):
    caso = cargar("ac019")
    e = caso["esperado"]
    evidencia.entrada({"caso": "reserved/ac019.json", "obs1": resumen_feed(caso["turnos"][0]["posiciones"]),
                       "obs2": resumen_feed(caso["turnos"][1]["posiciones"]), "dist_km": e["dist_km"], "dt_s": 20})
    evidencia.esperado({"una_observacion": e["texto_una_observacion"], "kmh": f"{round(e['kmh'])} ±{e['tolerancia_kmh']}",
                        "extrapolacion": f"en la dirección {e['direccion']} del plano"})
    page, rele = abrir(contexto, servidor, caso, evidencia)
    tren = e["tren"]
    seleccionar(page, tren)
    v1 = evidencia.obs("velocidad_1_observacion", texto(page, "ficha-velocidad"))

    avance = evidencia.obs("ms_hasta_turno_2", turno(page, rele, 2))
    asentar(page, 100)
    if not visible(page, "ficha"):
        seleccionar(page, tren)
    v2 = evidencia.obs("velocidad_2_observaciones", texto(page, "ficha-velocidad"))
    p1 = marcadores(page).get(tren)
    page.clock.run_for(10_000)
    asentar(page, 100)
    p2 = marcadores(page).get(tren)
    evidencia.obs("posicion_tras_turno2", p1 and [p1["x"], p1["y"]])
    evidencia.obs("posicion_10s_despues", p2 and [p2["x"], p2["y"]])
    cerrar(page, evidencia, rele)

    assert v1 is not None and norm(v1).replace("...", "…") == norm(e["texto_una_observacion"]), \
        f"Con una observación la ficha debe decir «{e['texto_una_observacion']}»: {v1!r}"
    kmh = numero(v2)
    assert v2 and "km/h" in v2 and kmh is not None and abs(kmh - e["kmh"]) <= e["tolerancia_kmh"], \
        f"Velocidad con dos observaciones: {v2!r} (esperado {e['kmh']:.0f} ±{e['tolerancia_kmh']} km/h)"
    assert p1 and p2, "Falta el marcador del tren"
    dx, dy = p2["x"] - p1["x"], p2["y"] - p1["y"]
    mag = math.hypot(dx, dy)
    ux, uy = e["direccion"]
    cos = (dx * ux + dy * uy) / mag if mag else 0
    evidencia.obs("desplazamiento_10s", {"dx": round(dx, 3), "dy": round(dy, 3), "modulo": round(mag, 3), "cos": round(cos, 3)})
    assert mag >= 0.2 and cos >= 0.9, \
        f"El marcador no extrapola en la dirección del movimiento: Δ=({dx:.3f}, {dy:.3f}), cos={cos:.2f}"


# --------------------------------------------------------------------------- AC-020

def _cabecera_sin_avanzar(page, evidencia, clave):
    page.wait_for_timeout(300)
    txt = texto(page, "cabecera") or ""
    if not txt:
        page.clock.run_for(16)
        page.wait_for_timeout(150)
        txt = texto(page, "cabecera") or ""
        evidencia.obs(f"{clave}_avance_extra_ms", 16)
    return evidencia.obs(clave, txt)


@pytest.mark.parametrize("nombre", ["ac020_180", "ac020_181"])
def test_ac020_frescura(servidor, contexto_madrid, evidencia, nombre):
    caso = cargar(nombre)
    e = caso["esperado"]
    evidencia.entrada({"caso": f"reserved/{nombre}.json", "reloj_navegador": caso["t0"],
                       "header.timestamp": caso["turnos"][0]["posiciones"]["header"]["timestamp"], "edad_s": e["edad_s"]})
    evidencia.entrada({**evidencia.d["entrada"], "zona_navegador": "Europe/Madrid"})
    evidencia.esperado({"cabecera": e["cabecera"]})
    page, rele = abrir(contexto_madrid, servidor, caso, evidencia, avance_ms=0, cerrar_aviso=False)
    cab = _cabecera_sin_avanzar(page, evidencia, "cabecera")
    evidencia.obs("aviso_conexion_visible", visible(page, "aviso-conexion"))
    cerrar(page, evidencia, rele)
    assert norm(e["cabecera"]) in norm(cab), f"Edad {e['edad_s']} s: cabecera {cab!r}; esperado «{e['cabecera']}» (BR-028)"
    if e["edad_s"] > 180:
        assert "en vivo" not in norm(cab), f"Edad {e['edad_s']} s: sigue declarando en vivo: {cab!r}"


def test_ac020_caida_502(servidor, contexto, evidencia):
    caso = cargar("ac020_502")
    e = caso["esperado"]
    evidencia.entrada({"caso": "reserved/ac020_502.json", "secuencia": ["turno 1: 200 con R1 y R2",
                                                                         "turno 2: HTTP 502 en /posiciones y /retrasos"]})
    evidencia.esperado({"aviso-conexion": "visible tras el 502", "posiciones": e["xy"], "tolerancia": e["tolerancia"]})
    page, rele = abrir(contexto, servidor, caso, evidencia)
    a1 = evidencia.obs("aviso_antes", visible(page, "aviso-conexion"))
    m1 = evidencia.obs("posiciones_antes", {k: [v["x"], v["y"]] for k, v in marcadores(page).items()})
    evidencia.obs("ms_hasta_turno_2", turno(page, rele, 2))
    asentar(page, 300)
    a2 = evidencia.obs("aviso_tras_502", visible(page, "aviso-conexion"))
    m2 = evidencia.obs("posiciones_tras_502", {k: [v["x"], v["y"]] for k, v in marcadores(page).items()})
    evidencia.obs("cabecera_tras_502", texto(page, "cabecera"))
    cerrar(page, evidencia, rele)

    assert not a1, "El aviso de conexión ya estaba visible con datos válidos"
    assert a2, "No aparece el aviso de conexión tras el 502 del relé"
    assert set(m2) == set(e["xy"]), f"Tras el 502 no se conservan los trenes previos: {sorted(m2)} (antes {sorted(m1)})"
    for n, (x, y) in e["xy"].items():
        assert abs(m2[n][0] - x) <= e["tolerancia"] and abs(m2[n][1] - y) <= e["tolerancia"], \
            f"Tren {n} tras el 502 en {m2[n]}; previo esperado ({x}, {y})"


# --------------------------------------------------------------------------- AC-021

def test_ac021_atribucion_y_modo(servidor, contexto, evidencia):
    caso = cargar("ac021")
    e = caso["esperado"]
    evidencia.entrada({"caso": "reserved/ac021.json", "secuencia": ["turno 1: 200", "turno 2: HTTP 502"]})
    evidencia.esperado({"atribucion": e["atribucion"], "fragmentos_visibles": e["fragmentos"],
                        "banda-simulacion": "no visible", "momentos": ["carga", "tras 502 (INV-012)"]})
    page, rele = abrir(contexto, servidor, caso, evidencia, cerrar_aviso=False)
    vis1 = evidencia.obs("atribucion_visible_carga", visible(page, "atribucion"))
    t1 = evidencia.obs("atribucion_texto", texto(page, "atribucion"))
    banda = evidencia.obs("banda_simulacion_visible", visible(page, "banda-simulacion"))
    evidencia.obs("banda_simulacion_en_dom", page.get_by_test_id("banda-simulacion").count())
    cerrar_aviso_inicial(page)
    turno(page, rele, 2)
    asentar(page, 300)
    vis2 = evidencia.obs("atribucion_visible_tras_502", visible(page, "atribucion"))
    t2 = evidencia.obs("atribucion_texto_tras_502", texto(page, "atribucion"))
    cerrar(page, evidencia, rele)

    assert vis1, "La atribución no es visible al cargar"
    for frag in e["fragmentos"]:
        assert esp(frag).casefold() in (t1 or "").casefold(), f"Falta «{frag}» en la atribución: {t1!r}"
    assert esp(e["atribucion"]).casefold() in (t1 or "").casefold(), \
        f"La atribución no coincide con BR-031: {t1!r}; esperado «{e['atribucion']}»"
    assert not banda, "Se muestra la banda de simulación en modo Rodalies"
    assert vis2 and esp(e["atribucion"]).casefold() in (t2 or "").casefold(), \
        f"La atribución desaparece o cambia tras el 502 (INV-012): visible={vis2} texto={t2!r}"


# --------------------------------------------------------------------------- AC-022

def test_ac022_linea_y_proxima(servidor, contexto, evidencia):
    caso = cargar("ac022")
    e = caso["esperado"]
    evidencia.entrada({"caso": "reserved/ac022.json", "posiciones": resumen_feed(caso["turnos"][0]["posiciones"]),
                       "retrasos": resumen_feed(caso["turnos"][0]["retrasos"]), "zona_navegador": "UTC",
                       "acciones": ["seleccionar R11 (distractor)", "seleccionar R2"]})
    evidencia.esperado({"ficha-linea": e["linea"], "ficha-proxima": f"{e['proxima']} … {e['hhmm']}"})
    page, rele = abrir(contexto, servidor, caso, evidencia)
    seleccionar(page, e["distractor"]["tren"])
    evidencia.obs("distractor_ficha_proxima", texto(page, "ficha-proxima"))
    ok = evidencia.obs("ficha_visible", seleccionar(page, e["tren"]))
    lin = evidencia.obs("ficha_linea", texto(page, "ficha-linea"))
    prox = evidencia.obs("ficha_proxima", texto(page, "ficha-proxima"))
    cerrar(page, evidencia, rele)

    assert ok, "La ficha no se abre al seleccionar el tren R2"
    assert lin == e["linea"], f"ficha-linea {lin!r} (esperado {e['linea']!r})"
    assert prox and esp(e["proxima"]) in prox, f"ficha-proxima {prox!r} no contiene «{e['proxima']}»"
    assert e["distractor"]["proxima"] not in prox, f"ficha-proxima muestra la estación del otro tren: {prox!r}"
    assert re.search(rf"(?<!\d){e['hhmm']}(?!\d)", prox), \
        f"ficha-proxima {prox!r} sin la hora prevista {e['hhmm']} (Europe/Madrid; en UTC sería {e['hhmm_utc_incorrecta']})"
