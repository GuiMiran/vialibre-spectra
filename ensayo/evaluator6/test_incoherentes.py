"""Pruebas de aceptación de caja negra del paquete 011 (AC-037..AC-040): retrasos estimados o publicados
incoherentes (viaje ya terminado, tope de +240 / −30 min).

Sin ver la implementación. Fuentes: specs/011-retraso-incoherente/spec.md (AC-037..AC-041, FR-046..FR-049),
.spectra/15-horario.md (BR-032..BR-039, INV-015) y ensayo/HARNESS.md (fase 3, paquetes 010 y 011).

Infraestructura copiada de evaluator5/test_retrasos.py (no se importa para que pytest no recoja sus pruebas):
servidor estático propio sobre CANDIDATE_DIR, relé y horario interceptados con page.route, page.clock
congelado en T0 (14:10 Madrid), navegador en zona UTC y evidencias jsonl.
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
               incoherente: el.getAttribute('data-ret-incoherente'),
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




def digitos(page, testid):
    t = texto(page, testid)
    return None if t is None else re.sub(r"\D", "", t)


def vista(s):
    return esp((s["fila"] or "") + " " + (s["ficha"] or ""))


def es_incoherente(m):
    return (m or {}).get("incoherente") == "true"


def comprobar_incoherente(t, s, e, texto_ficha):
    m = s["marcador"] or {}
    assert m, f"No hay marcador del tren {t}"
    assert m.get("nivel") == "desconocido", \
        f"Tren {t} ({e['regla']}): data-nivel {m.get('nivel')!r}; esperado 'desconocido'"
    assert es_incoherente(m), f"Tren {t} ({e['regla']}): data-ret-incoherente {m.get('incoherente')!r}; esperado 'true'"
    assert not s["en_llegadas"], f"Tren {t} ({e['regla']}) incoherente aparece en llegadas: {s['trenes_en_llegadas']}"
    assert s["ficha_visible"], f"Tren {t}: la ficha no se abre"
    assert norm(texto_ficha) in norm(s["ficha"]), f"Tren {t}: la ficha no dice «{texto_ficha}»: {s['ficha']!r}"
    assert norm(e["prohibido"]) not in norm(vista(s)), \
        f"Tren {t}: se muestra el valor incoherente «{e['prohibido']}»: {vista(s)!r}"


def comprobar_coherente(t, s, e):
    m = s["marcador"] or {}
    assert m, f"No hay marcador del tren {t}"
    assert not es_incoherente(m), f"Tren {t} coherente marcado data-ret-incoherente={m.get('incoherente')!r}"
    assert m.get("nivel") == e["nivel"], f"Tren {t}: data-nivel {m.get('nivel')!r}; esperado {e['nivel']!r}"
    if e["texto"].startswith("+"):
        n = int(re.sub(r"\D", "", e["texto"]))
        assert mas_min(n).search(vista(s)), f"Tren {t}: no se muestra «{e['texto']}»: {vista(s)!r}"
    else:
        n = int(re.sub(r"\D", "", e["texto"]))
        assert re.search(rf"(?<!\d){n} ?min adelantado", norm((s["ficha"] or "") + " " + (m.get("texto") or ""))), \
            f"Tren {t}: no se muestra «{e['texto']}»: ficha={s['ficha']!r}"
    assert s["en_llegadas"] == e["en_llegadas"], \
        f"Tren {t}: en_llegadas={s['en_llegadas']}; esperado {e['en_llegadas']} ({s['trenes_en_llegadas']})"


def preparar(caso_nombre, contexto, servidor, evidencia, extra_esperado=None):
    caso = cargar(caso_nombre)
    evidencia.entrada({**resumen(caso), "caso": f"reserved/{caso_nombre}.json"})
    evidencia.esperado({**caso["esperado"], **(extra_esperado or {})})
    page = abrir(contexto, servidor, caso, evidencia)
    assert page.hor.urls, "La página no pidió el horario del día (BR-032)"
    return caso, page


def totales(page, evidencia):
    return evidencia.obs("totales", {"total-retrasos": digitos(page, "total-retrasos"),
                                     "mediana": digitos(page, "mediana"),
                                     "incoherentes": texto(page, "incoherentes"),
                                     "incoherentes_visible": visible(page, "incoherentes")})


# --------------------------------------------------------------------------- AC-037

def test_ac037_viaje_terminado(servidor, contexto, evidencia):
    caso, page = preparar("ac037", contexto, servidor, evidencia)
    e = caso["esperado"]
    tot = totales(page, evidencia)
    s = estado(page, evidencia, e["literal"], "tren_terminado")
    sc = estado(page, evidencia, e["control"], "control")
    cerrar(page, evidencia)

    comprobar_coherente(e["control"], sc, e["trenes"][e["control"]])
    comprobar_incoherente(e["literal"], s, e["trenes"][e["literal"]], e["texto_ficha"])
    assert tot["total-retrasos"] == e["total_retrasos"], \
        f"total-retrasos {tot['total-retrasos']!r}; esperado {e['total_retrasos']!r} (solo el control +7)"
    assert tot["mediana"] == e["mediana"], \
        f"mediana {tot['mediana']!r}; esperado {e['mediana']!r} (los incoherentes no cuentan, INV-015)"


def test_ac037_regla_viaje_terminado_br038(servidor, contexto, evidencia):
    """Viaje terminado cuyo estimado (+200) no supera el tope: solo lo detecta BR-038/FR-046."""
    caso, page = preparar("ac037", contexto, servidor, evidencia)
    e = caso["esperado"]
    tot = totales(page, evidencia)
    s = estado(page, evidencia, e["aislado"], "tren_aislado")
    sc = estado(page, evidencia, e["control"], "control")
    cerrar(page, evidencia)

    comprobar_coherente(e["control"], sc, e["trenes"][e["control"]])
    comprobar_incoherente(e["aislado"], s, e["trenes"][e["aislado"]], e["texto_ficha"])
    assert tot["total-retrasos"] == e["total_retrasos"], f"total-retrasos {tot['total-retrasos']!r}; esperado 1"
    assert tot["mediana"] == e["mediana"], f"mediana {tot['mediana']!r}; esperado {e['mediana']!r}"


# --------------------------------------------------------------------------- AC-038

def test_ac038_retraso_grande_coherente(servidor, contexto, evidencia):
    caso, page = preparar("ac038", contexto, servidor, evidencia)
    e = caso["esperado"]
    tot = totales(page, evidencia)
    s = estado(page, evidencia, e["tren"], "tren")
    cerrar(page, evidencia)

    comprobar_coherente(e["tren"], s, e["trenes"][e["tren"]])
    assert tot["total-retrasos"] == e["total_retrasos"], f"total-retrasos {tot['total-retrasos']!r}; esperado 1"


# --------------------------------------------------------------------------- AC-039

def test_ac039_tope_absoluto(servidor, contexto, evidencia):
    caso, page = preparar("ac039", contexto, servidor, evidencia)
    e = caso["esperado"]
    tot = totales(page, evidencia)
    incos = [t for t, d in e["trenes"].items() if d.get("incoherente")]
    ss = {t: estado(page, evidencia, t, f"tren_{t}") for t in incos}
    sc = estado(page, evidencia, e["control"], "control")
    cerrar(page, evidencia)

    comprobar_coherente(e["control"], sc, e["trenes"][e["control"]])
    fallos = []
    for t, s in ss.items():
        try:
            comprobar_incoherente(t, s, e["trenes"][t], e["texto_ficha"])
        except AssertionError as err:
            fallos.append(str(err))
    assert not fallos, " | ".join(fallos)
    assert tot["total-retrasos"] == e["total_retrasos"], f"total-retrasos {tot['total-retrasos']!r}; esperado 1"
    assert tot["mediana"] == e["mediana"], f"mediana {tot['mediana']!r}; esperado {e['mediana']!r}"


def test_ac039_limites_coherentes(servidor, contexto, evidencia):
    caso, page = preparar("ac039_limites", contexto, servidor, evidencia)
    e = caso["esperado"]
    tot = totales(page, evidencia)
    ss = {t: estado(page, evidencia, t, f"tren_{t}") for t in e["trenes"]}
    cerrar(page, evidencia)

    for t, s in ss.items():
        comprobar_coherente(t, s, e["trenes"][t])
    assert tot["total-retrasos"] == e["total_retrasos"], f"total-retrasos {tot['total-retrasos']!r}; esperado 1"


# --------------------------------------------------------------------------- AC-040

@pytest.mark.parametrize("nombre", ["ac037", "ac039", "ac038", "ac039_limites"])
def test_ac040_contador(servidor, contexto, evidencia, nombre):
    caso, page = preparar(nombre, contexto, servidor, evidencia)
    n = caso["esperado"]["incoherentes"]
    evidencia.esperado({"incoherentes": f"«{n} con dato incoherente»" if n else "oculto o vacío"})
    vis = evidencia.obs("incoherentes_visible", visible(page, "incoherentes"))
    t = evidencia.obs("incoherentes", texto(page, "incoherentes"))
    evidencia.obs("marcadores_incoherentes", sorted(k for k, m in marcadores(page).items() if es_incoherente(m)))
    cerrar(page, evidencia)

    if n:
        assert vis and t, f"Hay {n} trenes incoherentes y `incoherentes` no se ve: {t!r}"
        assert re.search(rf"(?<!\d){n} con dato incoherente", norm(t)), \
            f"`incoherentes` dice {t!r}; esperado «{n} con dato incoherente»"
    else:
        assert not vis or not (t or "").strip(), f"Sin incoherentes, `incoherentes` se ve con {t!r}"
