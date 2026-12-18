"""Pruebas de aceptación de caja negra del paquete 010 (AC-031..AC-035): retraso de Rodalies estimado
con el horario oficial del día.

Sin ver la implementación. Fuentes: specs/010-retrasos-rodalies/spec.md (AC-031..AC-036,
FR-039..FR-045), .spectra/15-horario.md (BR-032..BR-037, INV-013/014) y ensayo/HARNESS.md
(ampliaciones de fase 3 y del paquete 010).

Infraestructura copiada de evaluator3 (no se importa para que pytest no recoja sus pruebas): servidor
estático propio sobre CANDIDATE_DIR, page.route sobre el relé (`…/posiciones`, `…/retrasos`, cualquier
host) y además sobre el horario (URL de BR-032 o cualquier URL que termine en `horario-rodalies.json`),
page.clock congelado en T0 y evidencias jsonl. El navegador está en zona UTC a propósito.
"""
from __future__ import annotations

import functools
import http.server
import json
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
HORARIO_POR_DEFECTO = "https://raw.githubusercontent.com/GuiMiran/vialibre-spectra/datos-horario/horario-rodalies.json"

VIS_SCRIPT = """
(() => {
  let estado = 'visible';
  const def = (obj) => {
    Object.defineProperty(obj, 'visibilityState', {configurable: true, get() { return estado; }});
    Object.defineProperty(obj, 'hidden', {configurable: true, get() { return estado === 'hidden'; }});
  };
  def(Document.prototype);
  def(document);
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
  .map(el => ({tren: el.getAttribute('data-tren'), nivel: el.getAttribute('data-nivel'),
               linea: el.getAttribute('data-linea'), estimado: el.getAttribute('data-ret-estimado'),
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


def esp(s):
    s = (s or "").replace("\u00a0", " ").replace("\u202f", " ").replace("\u2212", "-")
    s = re.sub(r"\s*·\s*", " · ", s)
    return re.sub(r"\s+", " ", s).strip()


def norm(s):
    return "".join(c for c in unicodedata.normalize("NFD", esp(s)) if unicodedata.category(c) != "Mn").casefold()


def mas_min(n):
    """Regex de «+N min» sin dígitos pegados delante."""
    return re.compile(rf"\+\s?{n}\s?min(?!\w)")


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
        route.fulfill(status=200, content_type="application/json; charset=utf-8",
                      headers={"Access-Control-Allow-Origin": "*", "Cache-Control": "no-store"},
                      body=json.dumps(cuerpo, ensure_ascii=False))

    def esperar(self, page, n, tipo="posiciones", timeout=TIMEOUT_MS, empujar=True):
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


class Horario:
    """Intercepta el horario del día: URL de BR-032 o cualquier URL que termine en horario-rodalies.json."""

    PATRON = re.compile(r"^https?://[^?#]*horario-rodalies\.json(\?.*)?$")

    def __init__(self, page, caso):
        self.cuerpo = caso["horario"]
        self.urls = []
        page.route(self.PATRON, self._manejar)

    def _manejar(self, route, request):
        self.urls.append(request.url)
        cors = {"Access-Control-Allow-Origin": "*", "Cache-Control": "no-store"}
        if self.cuerpo is None:
            route.fulfill(status=404, content_type="text/plain", headers=cors, body="404: Not Found")
        else:
            route.fulfill(status=200, content_type="application/json; charset=utf-8", headers=cors,
                          body=json.dumps(self.cuerpo, ensure_ascii=False))

    def esperar(self, page, timeout=3000):
        fin = time.monotonic() + timeout / 1000
        while not self.urls and time.monotonic() < fin:
            page.wait_for_timeout(50)
        return bool(self.urls)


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
    loc = page.locator(f'[data-testid="marcador"][data-tren="{tren}"]').first
    if not loc.count():
        return False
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
    page.wait_for_timeout(250)
    return avance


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
    # Zona UTC a propósito: fecha de servicio y medianoche deben salir en Europe/Madrid (BR-033/BR-034).
    ctx = navegador.new_context(viewport={"width": 1280, "height": 900}, timezone_id="UTC", locale="es-ES")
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


def abrir(ctx, servidor, caso, evidencia):
    """Página con reloj en T0, relé y horario interceptados; tras cargar el horario se sirve un turno más
    (20 s) para no depender de si el horario llega antes o después de la primera lectura del relé."""
    page = ctx.new_page()
    errores = []
    page.on("pageerror", lambda e: errores.append(str(e)))
    page.add_init_script(VIS_SCRIPT)
    rele = Rele(page, caso)
    hor = Horario(page, caso)
    t0 = datetime.fromtimestamp(caso["t0_ms"] / 1000, tz=timezone.utc)
    page.clock.install(time=t0)
    page.clock.pause_at(t0)
    page.goto(servidor + PAGINA)
    rele.esperar(page, 1)
    try:
        rele.esperar(page, 1, tipo="retrasos", timeout=1500, empujar=False)
    except AssertionError:
        pass
    hor.esperar(page)
    asentar(page, 300)
    cerrar_aviso_inicial(page)
    evidencia.obs("ms_turno_extra", turno(page, rele, 2))
    asentar(page, 300)
    page.errores, page.rele, page.hor = errores, rele, hor
    return page


def cerrar(page, evidencia):
    evidencia.obs("peticiones_horario", page.hor.urls[:4])
    evidencia.obs("peticiones_rele", page.rele.urls[:4])
    if page.errores:
        evidencia.obs("errores_js", page.errores[:5])


def resumen(caso):
    out = {"caso": None, "reloj_navegador": f"{caso['t0']} ({caso['t0_madrid']}), zona del navegador UTC",
           "fecha_servicio": caso["fecha_servicio"], "medianoche_madrid": caso["medianoche_madrid"], "trenes": []}
    tus = {e["tripUpdate"]["trip"]["tripId"]: e["tripUpdate"] for e in caso["turnos"][0]["retrasos"]["entity"]}
    for e in caso["turnos"][0]["posiciones"]["entity"]:
        v = e["vehicle"]
        t = tus.get(v["trip"]["tripId"], {})
        stu = (t.get("stopTimeUpdate") or [{}])[0]
        out["trenes"].append({"label": v["vehicle"]["label"], "tripId": v["trip"]["tripId"], "delay": t.get("delay"),
                              "stopId": stu.get("stopId"), "arrival.time": (stu.get("arrival") or {}).get("time")})
    h = caso["horario"]
    out["horario"] = "HTTP 404" if h is None else {"fecha": h["fecha"], "viajes": h["viajes"]}
    return out


def estado(page, evidencia, tren, clave):
    """Lee marcador, fila, ficha y fuente del tren; lo registra en la evidencia."""
    m = marcadores(page).get(tren)
    fl = filas(page)
    abierta = seleccionar(page, tren)
    ficha = texto(page, "ficha") if abierta else None
    fuente = texto(page, "ficha-retraso-fuente") if abierta else None
    d = {"marcador": m, "en_llegadas": any(f["tren"] == tren for f in fl),
         "fila": " ".join(f["texto"] for f in fl if f["tren"] == tren) or None,
         "ficha_visible": abierta, "ficha": ficha, "ficha-retraso-fuente": fuente,
         "trenes_en_llegadas": [f["tren"] for f in fl]}
    return evidencia.obs(clave, d)


# --------------------------------------------------------------------------- AC-031

def test_ac031_retraso_estimado(servidor, contexto, evidencia):
    caso = cargar("ac031")
    e = caso["esperado"]
    evidencia.entrada({**resumen(caso), "caso": "reserved/ac031.json"})
    evidencia.esperado({"tren": e["tren"], "texto": e["texto"], "data-nivel": e["nivel"], "en_llegadas": True,
                        "ficha-retraso-fuente": e["fuente"],
                        "nota": f"con medianoche UTC saldría {e['con_medianoche_utc']} min"})
    page = abrir(contexto, servidor, caso, evidencia)
    s = estado(page, evidencia, e["tren"], "tren")
    evidencia.obs("horario-dia", texto(page, "horario-dia"))
    cerrar(page, evidencia)

    m = s["marcador"] or {}
    assert page.hor.urls, "La página no pidió el horario del día (BR-032)"
    assert m, f"No hay marcador del tren {e['tren']}"
    assert m.get("nivel") == e["nivel"], f"data-nivel {m.get('nivel')!r}; esperado {e['nivel']!r} (+18 min estimado)"
    assert s["en_llegadas"], f"El tren +18 estimado no figura en llegadas: {s['trenes_en_llegadas']}"
    vista = (s["fila"] or "") + " " + (s["ficha"] or "")
    assert mas_min(18).search(esp(vista)), f"No se muestra «+18 min»: fila={s['fila']!r} ficha={s['ficha']!r}"
    assert norm(e["fuente"]) in norm((s["ficha-retraso-fuente"] or "") + " " + (s["ficha"] or "")), \
        f"La ficha no indica «{e['fuente']}»: fuente={s['ficha-retraso-fuente']!r} ficha={s['ficha']!r}"


# --------------------------------------------------------------------------- AC-032

def test_ac032_prioridad_publicado(servidor, contexto, evidencia):
    caso = cargar("ac032")
    e = caso["esperado"]
    evidencia.entrada({**resumen(caso), "caso": "reserved/ac032.json"})
    evidencia.esperado({"tren": e["tren"], "texto": e["texto"], "no": e["estimacion_ignorada"],
                        "data-nivel": e["nivel"], "ficha-retraso-fuente": e["fuente"],
                        "ficha_sin": e["prohibido_en_ficha"]})
    page = abrir(contexto, servidor, caso, evidencia)
    s = estado(page, evidencia, e["tren"], "tren")
    cerrar(page, evidencia)

    m = s["marcador"] or {}
    vista = esp((s["fila"] or "") + " " + (s["ficha"] or ""))
    assert m, f"No hay marcador del tren {e['tren']}"
    assert mas_min(5).search(vista), f"No se muestra «+5 min»: fila={s['fila']!r} ficha={s['ficha']!r}"
    assert not mas_min(18).search(vista), f"Se muestra la estimación +18 en lugar del delay publicado: {vista!r}"
    assert m.get("nivel") == e["nivel"], f"data-nivel {m.get('nivel')!r}; esperado {e['nivel']!r} (+5)"
    assert s["ficha_visible"], "La ficha no se abre"
    assert norm(e["fuente"]) in norm((s["ficha-retraso-fuente"] or "") + " " + (s["ficha"] or "")), \
        f"La ficha no indica «{e['fuente']}»: fuente={s['ficha-retraso-fuente']!r}"
    assert "estimad" not in norm(s["ficha"] or ""), f"La ficha dice «estimado» con delay publicado (INV-014): {s['ficha']!r}"


# --------------------------------------------------------------------------- AC-033

@pytest.mark.parametrize("nombre", ["ac033_404", "ac033_otrafecha", "ac033_ausente"])
def test_ac033_sin_horario(servidor, contexto, evidencia, nombre):
    caso = cargar(nombre)
    e = caso["esperado"]
    desconocidos = e.get("desconocidos") or [e["tren"]]
    evidencia.entrada({**resumen(caso), "caso": f"reserved/{nombre}.json"})
    evidencia.esperado({"desconocidos": desconocidos, "data-nivel": e["nivel"], "texto": e["texto"],
                        "fuera_de_llegadas": True, "control": e["control"],
                        "horario-dia": e.get("horario_dia") or f"día cargado ({' | '.join(e['horario_dia_contiene'])})"})
    page = abrir(contexto, servidor, caso, evidencia)
    hd_vis = evidencia.obs("horario-dia_visible", visible(page, "horario-dia"))
    hd = evidencia.obs("horario-dia", texto(page, "horario-dia"))
    ss = {t: estado(page, evidencia, t, f"tren_{t}") for t in desconocidos}
    sc = estado(page, evidencia, e["control"]["tren"], "control")
    cerrar(page, evidencia)

    for t, s in ss.items():
        m = s["marcador"] or {}
        assert m, f"No hay marcador del tren {t}"
        assert m.get("nivel") == "desconocido", f"Tren {t}: data-nivel {m.get('nivel')!r}; esperado 'desconocido'"
        assert not s["en_llegadas"], f"Tren {t} sin dato aparece en llegadas: {s['trenes_en_llegadas']}"
        assert norm(e["texto"]) in norm((s["ficha"] or "") + " " + (m.get("texto") or "")), \
            f"Tren {t}: no aparece «{e['texto']}»: ficha={s['ficha']!r} marcador={m.get('texto')!r}"
    assert mas_min(7).search(esp((sc["fila"] or "") + " " + (sc["ficha"] or ""))), \
        f"Control {e['control']['tren']} sin «+7 min» (la página no procesa bien el feed): {sc}"
    assert hd_vis and hd, f"horario-dia no visible: {hd!r}"
    if e.get("horario_dia"):
        assert norm(e["horario_dia"]) in norm(hd), f"horario-dia {hd!r}; esperado «{e['horario_dia']}»"
    else:
        assert any(norm(x) in norm(hd) for x in e["horario_dia_contiene"]), \
            f"horario-dia {hd!r} no muestra el día cargado 2026-12-18"
        assert e["horario_dia_no"] not in norm(hd), f"horario-dia dice no disponible con horario válido: {hd!r}"


# --------------------------------------------------------------------------- AC-034

def test_ac034_adelanto_redondeo(servidor, contexto, evidencia):
    caso = cargar("ac034")
    e = caso["esperado"]
    evidencia.entrada({**resumen(caso), "caso": "reserved/ac034.json", "diferencia_s": -90})
    evidencia.esperado({"tren": e["tren"], "texto": e["texto"], "data-nivel": e["nivel"], "fuera_de_llegadas": True,
                        "no": e["incorrectos"]})
    page = abrir(contexto, servidor, caso, evidencia)
    s = estado(page, evidencia, e["tren"], "tren")
    cerrar(page, evidencia)

    m = s["marcador"] or {}
    vista = norm((s["ficha"] or "") + " " + (m.get("texto") or ""))
    assert m, f"No hay marcador del tren {e['tren']}"
    assert re.search(r"(?<!\d)1 ?min adelantado", vista), f"No se muestra «1 min adelantado»: {vista!r}"
    assert not re.search(r"(?<!\d)2 ?min adelantado", vista), f"Redondeo incorrecto (2 min): {vista!r}"
    assert m.get("nivel") == e["nivel"], f"data-nivel {m.get('nivel')!r}; esperado {e['nivel']!r}"
    assert not s["en_llegadas"], f"Un tren adelantado figura en llegadas: {s['trenes_en_llegadas']}"


# --------------------------------------------------------------------------- AC-035

def test_ac035_numero_tren(servidor, contexto, evidencia):
    caso = cargar("ac035")
    e = caso["esperado"]
    evidencia.entrada({**resumen(caso), "caso": "reserved/ac035.json"})
    evidencia.esperado({"numero": e["tren"], "en": "ficha y (lista o data-tren del marcador)",
                        "ficha_sin": e["prohibido"]})
    page = abrir(contexto, servidor, caso, evidencia)
    evidencia.obs("data-tren_marcadores", sorted(k or "" for k in marcadores(page)))
    s = estado(page, evidencia, e["tren"], "tren")
    cerrar(page, evidencia)

    num = re.compile(rf"(?<!\d){e['tren']}(?!\d)")
    assert s["marcador"], f"Ningún marcador con data-tren={e['tren']!r}"
    assert s["ficha_visible"] and num.search(s["ficha"] or ""), f"La ficha no muestra {e['tren']}: {s['ficha']!r}"
    assert e["prohibido"] not in (s["ficha"] or ""), f"La ficha muestra la etiqueta en bruto: {s['ficha']!r}"
    assert (s["en_llegadas"] and num.search(s["fila"] or "")) or s["marcador"]["tren"] == e["tren"], \
        f"Ni la lista ni el marcador muestran {e['tren']}: fila={s['fila']!r}"
    if s["en_llegadas"]:
        assert e["prohibido"] not in (s["fila"] or ""), f"La fila muestra la etiqueta en bruto: {s['fila']!r}"
