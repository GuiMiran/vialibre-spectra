"""Pruebas de aceptación de caja negra del paquete 004 (AC-028..AC-030): rutas de Rodalies clicables.

Sin ver la implementación. Fuentes: specs/004-rutas-rodalies/spec.md (FR-018..FR-020, AC-028..AC-030),
ensayo/HARNESS.md y la estructura de `rodalies/data/base-cat.json` (claves y color de `lineas`).

Infraestructura reutilizada de evaluator3 (copiada, no importada, para que pytest no recoja sus pruebas):
servidor estático sobre CANDIDATE_DIR, page.route sobre el relé (`…/posiciones`, `…/retrasos`, cualquier
host), page.clock congelado en T0, visibilidad redefinida y evidencias jsonl.
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
RESERVED = AQUI / "reserved"
CANDIDATE_DIR = Path(os.environ.get("CANDIDATE_DIR", str(Path(__file__).resolve().parents[2] / "app"))).resolve()
PAGINA = "rodalies/index.html"
BASE_CAT = CANDIDATE_DIR / "rodalies" / "data" / "base-cat.json"
EVIDENCE = Path(os.environ.get("EVAL_EVIDENCE", str(AQUI / "evidence.jsonl")))
TIMEOUT_MS = int(os.environ.get("EVAL_TIMEOUT_MS", "5000"))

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

JS_N_MARCADORES = ("() => Array.from(document.querySelectorAll('[data-testid=\"marcador\"]')).filter(el => ("
                   + JS_VISIBLE_EL + ")(el)).map(el => el.getAttribute('data-tren'))")

# Elementos con geometría dentro de #capa-ruta: path con d, polyline/polygon con points, line, o cualquier
# elemento gráfico cuyo getBBox tenga área o longitud > 0.
JS_CAPA = """
() => {
  const capa = document.querySelector('#capa-ruta');
  if (!capa) return {existe: false};
  const geo = [];
  for (const el of capa.querySelectorAll('path, polyline, polygon, line, circle, ellipse, rect')) {
    const tag = el.tagName.toLowerCase();
    let firma = '';
    if (tag === 'path') firma = (el.getAttribute('d') || '').trim();
    else if (tag === 'polyline' || tag === 'polygon') firma = (el.getAttribute('points') || '').trim();
    else firma = ['x1','y1','x2','y2','cx','cy','r','x','y','width','height'].map(a => el.getAttribute(a)).join(',');
    let bb = null;
    try { const b = el.getBBox(); bb = [b.x, b.y, b.width, b.height].map(v => Math.round(v * 10) / 10); } catch (e) {}
    const tieneTrazo = (tag === 'path' || tag === 'polyline' || tag === 'polygon') ? firma.length > 0 : true;
    if (tieneTrazo && bb && (bb[2] > 0 || bb[3] > 0)) geo.push({tag, firma: firma.slice(0, 120), largo: firma.length, bbox: bb});
  }
  return {existe: true, hijos: capa.childElementCount, geometria: geo};
}
"""

# Botones accesibles (role=button explícito o <button>), fuera de los marcadores, con su nombre accesible
# aproximado (aria-label > aria-labelledby > title > texto), aria-pressed y los colores computados
# (propio, descendientes y pseudo-elementos ::before/::after).
JS_BOTONES = """
() => {
  const props = ['color', 'backgroundColor', 'borderTopColor', 'borderRightColor', 'borderBottomColor',
                 'borderLeftColor', 'outlineColor', 'fill', 'stroke', 'textDecorationColor', 'boxShadow',
                 'backgroundImage'];
  const visible = %s;
  const cols = (el) => {
    const out = [];
    const take = (cs) => { for (const p of props) { const v = cs[p]; if (v) out.push(v); }
                           for (const v of [cs.getPropertyValue('--color'), cs.getPropertyValue('--linea')]) if (v) out.push(v.trim()); };
    take(getComputedStyle(el));
    take(getComputedStyle(el, '::before'));
    take(getComputedStyle(el, '::after'));
    const st = el.getAttribute('style'); if (st) out.push(st);
    for (const a of ['fill', 'stroke', 'data-color']) { const v = el.getAttribute(a); if (v) out.push(v); }
    return out;
  };
  const nombre = (el) => {
    const al = el.getAttribute('aria-label'); if (al && al.trim()) return al.trim();
    const lb = el.getAttribute('aria-labelledby');
    if (lb) { const t = lb.split(/\\s+/).map(id => (document.getElementById(id) || {}).textContent || '').join(' ').trim(); if (t) return t; }
    const tx = (el.textContent || '').replace(/\\s+/g, ' ').trim(); if (tx) return tx;
    return (el.getAttribute('title') || '').trim();
  };
  const els = Array.from(document.querySelectorAll('button, [role="button"]'))
    .filter(el => !el.closest('[data-testid="marcador"]') && el.getAttribute('role') !== 'presentation');
  return els.map((el, i) => {
    el.setAttribute('data-eval4-idx', String(i));
    const anc = [];
    for (let p = el.parentElement; p && anc.length < 6; p = p.parentElement)
      anc.push([p.tagName.toLowerCase(), p.id, (p.getAttribute('class') || ''), p.getAttribute('aria-label') || '',
                p.getAttribute('data-testid') || ''].filter(Boolean).join('|'));
    const desc = [el, ...el.querySelectorAll('*')].flatMap(cols);
    return {idx: i, nombre: nombre(el), pressed: el.getAttribute('aria-pressed'), visible: visible(el),
            disabled: el.disabled === true || el.getAttribute('aria-disabled') === 'true',
            colores: desc, ancestros: anc};
  });
}
""" % JS_VISIBLE_EL


# --------------------------------------------------------------------------- utilidades

def cargar(nombre):
    return json.loads((RESERVED / f"{nombre}.json").read_text(encoding="utf-8"))


def lineas_esperadas():
    """Claves y color de `lineas` en la cartografía estática del candidato (FR-018)."""
    if BASE_CAT.is_file():
        return {k: v.get("color") for k, v in json.loads(BASE_CAT.read_text(encoding="utf-8"))["lineas"].items()}
    return cargar("rutas")["esperado"]["lineas"]


def patron_linea(linea):
    # «R1» no casa con «R11», «R2» no casa con «R2S» y tampoco con etiquetas de tren tipo «R1-25821».
    return re.compile(rf"(?<![\w-]){re.escape(linea)}(?![\w-])", re.I)


def rgb(hexa):
    h = hexa.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def tiene_color(colores, hexa):
    r, g, b = rgb(hexa)
    pat = re.compile(rf"rgba?\(\s*{r}\s*,\s*{g}\s*,\s*{b}\s*(,\s*(?!0(\.0+)?\s*\))[\d.]+\s*)?\)")
    pat_sp = re.compile(rf"rgba?\(\s*{r}\s+{g}\s+{b}\b")
    return any(pat.search(c) or pat_sp.search(c) or hexa.lower() in c.lower() for c in colores)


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
        page.route(self.PATRON, self._manejar)

    def _manejar(self, route, request):
        tipo = self.PATRON.match(request.url).group(1)
        k = self.cuenta[tipo]
        self.cuenta[tipo] += 1
        cuerpo = self.turnos[min(k, len(self.turnos) - 1)][tipo]
        route.fulfill(status=200, content_type="application/json; charset=utf-8",
                      headers={"Access-Control-Allow-Origin": "*", "Cache-Control": "no-store"},
                      body=json.dumps(cuerpo, ensure_ascii=False))

    def esperar(self, page, n, tipo="posiciones", timeout=TIMEOUT_MS, empujar=True):
        inicio = time.monotonic()
        fin, ultimo = inicio + timeout / 1000, inicio
        while self.cuenta[tipo] < n:
            ahora = time.monotonic()
            if ahora > fin:
                raise AssertionError(f"Se esperaban {n} peticiones a /{tipo}; hubo {self.cuenta[tipo]}")
            if empujar and ahora - inicio > 1.5 and ahora - ultimo > 0.5:
                page.clock.run_for(16)
                ultimo = ahora
            page.wait_for_timeout(25)


def asentar(page, ms=300, real_ms=150):
    page.wait_for_timeout(real_ms)
    if ms:
        page.clock.run_for(ms)
    page.wait_for_timeout(80)


def visible(page, testid):
    return page.evaluate("(sel) => Array.from(document.querySelectorAll(sel)).some(el => (" + JS_VISIBLE_EL
                         + ")(el))", f'[data-testid="{testid}"]')


def trenes(page):
    return sorted(page.evaluate(JS_N_MARCADORES))


def capa(page):
    return page.evaluate(JS_CAPA)


def botones_linea(page, lineas):
    """Para cada línea, el botón accesible que la nombra (prefiere visible y con aria-pressed)."""
    todos = page.evaluate(JS_BOTONES)
    out = {}
    for linea in lineas:
        pat = patron_linea(linea)
        cands = [b for b in todos if pat.search(b["nombre"] or "")]
        cands.sort(key=lambda b: (not b["visible"], b["pressed"] is None, len(b["nombre"])))
        out[linea] = cands[0] if cands else None
    return out


def pulsar(page, boton):
    loc = page.locator(f'[data-eval4-idx="{boton["idx"]}"]').first
    try:
        loc.click(timeout=1500)
    except Exception:
        loc.dispatch_event("click")
    asentar(page, 100)


def pressed(page, boton):
    return page.locator(f'[data-eval4-idx="{boton["idx"]}"]').first.get_attribute("aria-pressed")


def pressed_todos(page, botones):
    return {k: (pressed(page, b) if b else None) for k, b in botones.items()}


def resumen_capa(c):
    if not c.get("existe"):
        return "sin #capa-ruta"
    return {"hijos": c["hijos"], "n_geometria": len(c["geometria"]), "geometria": c["geometria"][:3]}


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


@pytest.fixture
def pagina(servidor, contexto, evidencia):
    """Página de Rodalies con reloj congelado en T0, relé interceptado (3 trenes R1/R2/R4) y aviso cerrado."""
    caso = cargar("rutas")
    page = contexto.new_page()
    errores = []
    page.on("pageerror", lambda e: errores.append(str(e)))
    page.add_init_script(VIS_SCRIPT)
    rele = Rele(page, caso)
    t0 = datetime.fromtimestamp(caso["t0_ms"] / 1000, tz=timezone.utc)
    page.clock.install(time=t0)
    page.clock.pause_at(t0)
    page.goto(servidor + PAGINA)
    rele.esperar(page, 1)
    try:
        rele.esperar(page, 1, tipo="retrasos", timeout=1500, empujar=False)
    except AssertionError:
        pass
    asentar(page, 300)
    if visible(page, "aviso-inicial") and visible(page, "cerrar-aviso"):
        page.get_by_test_id("cerrar-aviso").first.click()
        asentar(page, 100)
    page.caso = caso
    yield page
    if errores:
        evidencia.obs("errores_js", errores[:5])


def preparar(page, evidencia, lineas, requeridas=("R1",)):
    lin = lineas_esperadas()
    evidencia.entrada({"caso": "reserved/rutas.json", "trenes": page.caso["esperado"]["marcadores"],
                       "lineas_base_cat": len(lin)})
    t = evidencia.obs("marcadores_iniciales", trenes(page))
    assert t, "Precondición: no hay marcadores visibles con el caso de 3 trenes"
    bots = botones_linea(page, lineas)
    falta = [k for k in requeridas if bots.get(k) is None]
    evidencia.obs("botones", {k: (b and {"nombre": b["nombre"], "aria-pressed": b["pressed"]})
                              for k, b in bots.items() if k in requeridas or b is None})
    assert not falta, f"No hay botón accesible para {falta}"
    return t, {k: b for k, b in bots.items() if b is not None}


# --------------------------------------------------------------------------- AC-028

def test_ac028_leyenda_botones(pagina, evidencia):
    lin = lineas_esperadas()
    evidencia.entrada({"caso": "reserved/rutas.json", "base_cat": str(BASE_CAT), "lineas": list(lin)})
    evidencia.esperado("Un botón accesible (role button, nombre con la línea) por cada clave de `lineas`, "
                       "visible y con su color de base-cat.json")
    bots = botones_linea(pagina, lin)
    obs = {}
    faltan, invisibles, sin_color = [], [], []
    for k, b in bots.items():
        if b is None:
            faltan.append(k)
            obs[k] = None
            continue
        ok_color = tiene_color(b["colores"], lin[k]) if lin[k] else True
        obs[k] = {"nombre": b["nombre"], "visible": b["visible"], "color_esperado": lin[k], "color_ok": ok_color,
                  "ancestros": b["ancestros"][:3]}
        if not b["visible"]:
            invisibles.append(k)
        if not ok_color:
            sin_color.append(k)
            obs[k]["colores_vistos"] = sorted(set(c for c in b["colores"] if c not in
                                                  ("none", "rgba(0, 0, 0, 0)", "")))[:12]
    evidencia.obs("botones", obs)
    assert not faltan, f"Faltan botones accesibles para: {faltan}"
    assert not invisibles, f"Botones no visibles: {invisibles}"
    assert not sin_color, f"Botones sin el color de su línea: {sin_color}"


# --------------------------------------------------------------------------- AC-029

def test_ac029_pulsar_r1(pagina, evidencia):
    t0, bots = preparar(pagina, evidencia, ["R1"])
    evidencia.esperado({"#capa-ruta": "≥1 elemento con geometría", "R1 aria-pressed": "true",
                        "marcadores visibles": t0})
    evidencia.obs("capa_antes", resumen_capa(capa(pagina)))
    pulsar(pagina, bots["R1"])
    c = evidencia.obs("capa_tras_R1", resumen_capa(capa(pagina)))
    p = evidencia.obs("aria_pressed_R1", pressed(pagina, bots["R1"]))
    t1 = evidencia.obs("marcadores_tras_R1", trenes(pagina))
    assert isinstance(c, dict), "No existe #capa-ruta"
    assert c["n_geometria"] >= 1, f"#capa-ruta sin trazado tras pulsar R1: {c}"
    assert p == "true", f"aria-pressed de R1 = {p!r}; se esperaba 'true'"
    assert len(t1) == len(t0), f"Cambió el número de marcadores visibles: {len(t0)} → {len(t1)}"


# --------------------------------------------------------------------------- AC-030

def test_ac030_repulsar_limpia(pagina, evidencia):
    t0, bots = preparar(pagina, evidencia, ["R1"])
    evidencia.esperado({"tras R1 ×2": "#capa-ruta sin geometría y R1 aria-pressed=false", "marcadores": t0})
    pulsar(pagina, bots["R1"])
    c1 = evidencia.obs("capa_tras_R1", resumen_capa(capa(pagina)))
    pulsar(pagina, bots["R1"])
    c2 = evidencia.obs("capa_tras_R1_otra_vez", resumen_capa(capa(pagina)))
    p = evidencia.obs("aria_pressed_R1", pressed(pagina, bots["R1"]))
    t2 = evidencia.obs("marcadores", trenes(pagina))
    assert isinstance(c1, dict) and c1["n_geometria"] >= 1, f"Precondición: R1 no dibujó trazado: {c1}"
    assert c2["n_geometria"] == 0, f"#capa-ruta no se vacía al repulsar R1: {c2}"
    assert p == "false", f"aria-pressed de R1 = {p!r} tras repulsar; se esperaba 'false'"
    assert len(t2) == len(t0), f"Cambió el número de marcadores visibles: {len(t0)} → {len(t2)}"


def test_ac030_r2_sustituye(pagina, evidencia):
    lin = list(lineas_esperadas())
    t0, bots = preparar(pagina, evidencia, lin, ("R1", "R2"))
    evidencia.esperado({"R1 y luego R2": "#capa-ruta con el trazado de R2 (distinto del de R1), solo R2 "
                        "aria-pressed=true", "marcadores": t0})
    pulsar(pagina, bots["R1"])
    c1raw = capa(pagina)
    c1 = evidencia.obs("capa_tras_R1", resumen_capa(c1raw))
    pulsar(pagina, bots["R2"])
    c2raw = capa(pagina)
    c2 = evidencia.obs("capa_tras_R2", resumen_capa(c2raw))
    ps = evidencia.obs("aria_pressed", {k: v for k, v in pressed_todos(pagina, bots).items() if v != "false"})
    t2 = evidencia.obs("marcadores", trenes(pagina))
    assert isinstance(c1, dict) and c1["n_geometria"] >= 1, f"Precondición: R1 no dibujó trazado: {c1}"
    assert c2["n_geometria"] >= 1, f"#capa-ruta sin trazado tras pulsar R2: {c2}"
    firmas1 = sorted((g["tag"], g["firma"], g["largo"]) for g in c1raw["geometria"])
    firmas2 = sorted((g["tag"], g["firma"], g["largo"]) for g in c2raw["geometria"])
    assert firmas2 != firmas1, "El trazado tras pulsar R2 es idéntico al de R1 (no se sustituyó)"
    assert not set(f[:2] for f in firmas1) & set(f[:2] for f in firmas2), \
        "Tras pulsar R2 sigue en #capa-ruta parte del trazado de R1"
    activos = sorted(k for k, v in ps.items() if v == "true")
    assert activos == ["R2"], f"Botones con aria-pressed=true tras pulsar R2: {activos}; se esperaba solo R2"
    assert len(t2) == len(t0), f"Cambió el número de marcadores visibles: {len(t0)} → {len(t2)}"


def test_ac030_escape_limpia(pagina, evidencia):
    lin = list(lineas_esperadas())
    t0, bots = preparar(pagina, evidencia, lin)
    evidencia.esperado({"R1 y Escape (FR-020)": "#capa-ruta sin geometría y ningún botón aria-pressed=true",
                        "marcadores": t0})
    pulsar(pagina, bots["R1"])
    c1 = evidencia.obs("capa_tras_R1", resumen_capa(capa(pagina)))
    pagina.keyboard.press("Escape")
    asentar(pagina, 100)
    c2 = evidencia.obs("capa_tras_Escape", resumen_capa(capa(pagina)))
    ps = evidencia.obs("aria_pressed_true", sorted(k for k, v in pressed_todos(pagina, bots).items() if v == "true"))
    t2 = evidencia.obs("marcadores", trenes(pagina))
    assert isinstance(c1, dict) and c1["n_geometria"] >= 1, f"Precondición: R1 no dibujó trazado: {c1}"
    assert c2["n_geometria"] == 0, f"#capa-ruta no se vacía con Escape: {c2}"
    assert not ps, f"Siguen activos tras Escape: {ps}"
    assert len(t2) == len(t0), f"Cambió el número de marcadores visibles: {len(t0)} → {len(t2)}"
