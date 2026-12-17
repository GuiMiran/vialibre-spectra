"""Pruebas de aceptación de caja negra (AG-002) para Vía libre.

- Sirve el candidato (CANDIDATE_DIR) como ficheros estáticos con un servidor propio.
- Intercepta /api/base, /api/red y /api/estado con page.route y responde con los
  casos reservados de ./reserved, contando las peticiones.
- Controla reloj (page.clock), visibilidad (document.visibilityState redefinido +
  visibilitychange), ancho de ventana, prefers-reduced-motion y localStorage.
- Cada prueba registra entrada, esperado y observado en EVAL_EVIDENCE (jsonl),
  que run_eval.py combina con el resultado de pytest.

Selectores: HARNESS.md (data-testid).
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
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

import pytest
from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
RESERVED = AQUI / "reserved"
CANDIDATE_DIR = Path(os.environ.get("CANDIDATE_DIR", str(Path(__file__).resolve().parents[2] / "app")))
EVIDENCE = Path(os.environ.get("EVAL_EVIDENCE", str(AQUI / "evidence.jsonl")))
TIMEOUT_MS = int(os.environ.get("EVAL_TIMEOUT_MS", "5000"))

COMUN = json.loads((RESERVED / "comun.json").read_text(encoding="utf-8"))

# Redefine la visibilidad del documento y expone un helper para cambiarla.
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

JS_MARCADORES = """
() => Array.from(document.querySelectorAll('[data-testid="marcador"]'))
  .filter(el => !el.closest('[hidden]') && (el.checkVisibility ? el.checkVisibility({visibilityProperty: true}) : true))
  .map(el => ({tren: el.getAttribute('data-tren'), nivel: el.getAttribute('data-nivel'),
               x: parseFloat(el.getAttribute('data-x')), y: parseFloat(el.getAttribute('data-y'))}))
"""

JS_FILAS = """
() => Array.from(document.querySelectorAll('[data-testid="fila-llegada"]'))
  .filter(el => !el.closest('[hidden]') && (el.checkVisibility ? el.checkVisibility({visibilityProperty: true}) : true))
  .map(el => ({tren: el.getAttribute('data-tren'), texto: (el.textContent || '').replace(/\\s+/g, ' ').trim(),
               tabindex: el.getAttribute('tabindex')}))
"""

JS_GEOMETRIA = """
() => {
  const svg = document.querySelector('[data-testid="mapa"]');
  if (!svg) return null;
  const num = s => ((s || '').match(/-?\\d*\\.?\\d+(?:e[-+]?\\d+)?/gi) || []).map(Number);
  const seqs = [];
  svg.querySelectorAll('line').forEach(l => seqs.push(['x1','y1','x2','y2'].map(a => parseFloat(l.getAttribute(a)))));
  svg.querySelectorAll('path').forEach(p => seqs.push(num(p.getAttribute('d'))));
  svg.querySelectorAll('polyline,polygon').forEach(p => seqs.push(num(p.getAttribute('points'))));
  return {seqs, texto: svg.textContent || '', paths: svg.querySelectorAll('path').length};
}
"""

JS_VISIBLE = """
(sel) => {
  const el = document.querySelector(sel);
  if (!el) return false;
  if (el.closest('[hidden]')) return false;
  const cs = getComputedStyle(el);
  if (cs.display === 'none' || cs.visibility === 'hidden') return false;
  return el.checkVisibility ? el.checkVisibility({visibilityProperty: true}) : true;
}
"""


# --------------------------------------------------------------------------- utilidades

def cargar(nombre):
    return json.loads((RESERVED / f"{nombre}.json").read_text(encoding="utf-8"))


def t0_de(caso):
    return datetime.fromtimestamp(caso["t0_ms"] / 1000, tz=timezone.utc)


def contiene_secuencia(seqs, objetivo, tol=0.01):
    n = len(objetivo)
    for s in seqs:
        for i in range(0, len(s) - n + 1):
            if all(abs(s[i + j] - objetivo[j]) <= tol for j in range(n)):
                return True
    return False


def contiene_segmento(seqs, seg):
    x1, y1, x2, y2 = seg
    return contiene_secuencia(seqs, [x1, y1, x2, y2]) or contiene_secuencia(seqs, [x2, y2, x1, y1])


def numeros(s):
    return [float(v) for v in re.findall(r"-?\d*\.?\d+", s)]


def norm(s):
    return (s or "").casefold()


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


class Api:
    """Intercepta /api/* y cuenta peticiones."""

    PATRON = re.compile(r"^https?://[^/]+/api/(base|red|estado)/?(\?.*)?$")

    def __init__(self, page, caso, comun=COMUN):
        self.caso = caso
        self.base = caso.get("base", comun["base"])
        self.redes = caso.get("red", comun["red"])
        self.estados = caso["estados"]
        self.cuenta = {"base": 0, "red": 0, "estado": 0}
        self.urls = {"base": [], "red": [], "estado": []}
        self.version_servida = None
        page.route(self.PATRON, self._manejar)

    def _json(self, route, obj, status=200):
        route.fulfill(status=status, content_type="application/json; charset=utf-8",
                      headers={"Cache-Control": "no-store"}, body=json.dumps(obj, ensure_ascii=False))

    def _manejar(self, route, request):
        tipo = self.PATRON.match(request.url).group(1)
        k = self.cuenta[tipo]
        self.cuenta[tipo] += 1
        self.urls[tipo].append(request.url)
        if tipo == "base":
            self._json(route, self.base)
        elif tipo == "red":
            q = urlparse(request.url).query
            ver = None
            for v in self.redes:
                if re.search(rf"(^|[=&]){re.escape(v)}($|&)", q):
                    ver = v
            ver = ver or self.version_servida or "r1"
            self._json(route, self.redes.get(ver, []))
        else:
            e = self.estados[min(k, len(self.estados) - 1)]
            if "__status" in e:
                route.fulfill(status=e["__status"], content_type="text/plain", body="Service Unavailable")
            else:
                self.version_servida = e.get("red", self.version_servida)
                self._json(route, e)

    def esperar(self, page, tipo, n, timeout=TIMEOUT_MS):
        fin = time.monotonic() + timeout / 1000
        while self.cuenta[tipo] < n:
            if time.monotonic() > fin:
                raise AssertionError(f"Se esperaban {n} peticiones a /api/{tipo}; hubo {self.cuenta[tipo]}")
            page.wait_for_timeout(25)


def asentar(page, ms=300, real_ms=150):
    """Deja resolver promesas (tiempo real) y avanza el reloj falso `ms` (timers y rAF)."""
    page.wait_for_timeout(real_ms)
    if ms:
        page.clock.run_for(ms)
    page.wait_for_timeout(80)


def visible(page, testid):
    return page.evaluate(JS_VISIBLE, f'[data-testid="{testid}"]')


def texto(page, testid):
    loc = page.get_by_test_id(testid)
    return loc.first.text_content().strip() if loc.count() else None


def marcadores(page):
    return page.evaluate(JS_MARCADORES)


def filas(page):
    return page.evaluate(JS_FILAS)


def view_box(page):
    vb = page.get_by_test_id("mapa").first.get_attribute("viewBox")
    return numeros(vb) if vb else None


def set_visibilidad(page, v):
    page.evaluate("v => window.__evalSetVisibility(v)", v)


def cerrar_aviso_inicial(page):
    if visible(page, "aviso-inicial"):
        page.get_by_test_id("cerrar-aviso").first.click()
        asentar(page, 100)


def turno(page, api, n_esperado, ms=20_000):
    """Avanza un turno de actualización y espera la consulta n_esperado."""
    page.clock.run_for(ms)
    api.esperar(page, "estado", n_esperado)


# --------------------------------------------------------------------------- fixtures

@pytest.fixture(scope="session")
def servidor():
    if not (CANDIDATE_DIR / "index.html").is_file():
        pytest.skip(f"Sin candidato: no existe {CANDIDATE_DIR / 'index.html'}")

    class Silencioso(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

    handler = functools.partial(Silencioso, directory=str(CANDIDATE_DIR))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    hilo = threading.Thread(target=srv.serve_forever, daemon=True)
    hilo.start()
    yield f"http://127.0.0.1:{srv.server_port}/"
    srv.shutdown()


@pytest.fixture(scope="session")
def navegador():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def nuevo_contexto(navegador):
    creados = []

    def crear(ancho=1280, alto=900, **kw):
        ctx = navegador.new_context(viewport={"width": ancho, "height": alto}, timezone_id="UTC",
                                    locale="es-ES", **kw)
        ctx.set_default_timeout(TIMEOUT_MS)
        creados.append(ctx)
        return ctx

    yield crear
    for c in creados:
        c.close()


@pytest.fixture
def evidencia(request):
    ev = Evidencia(request.node.name)
    yield ev
    EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
    with EVIDENCE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(ev.d, ensure_ascii=False, default=str) + "\n")


def abrir(ctx, servidor, caso, reduced_motion=None, cerrar_aviso=True, avance_ms=300):
    """Página nueva con reloj congelado en T0, API interceptada y primera instantánea pintada."""
    page = ctx.new_page()
    errores = []
    page.on("pageerror", lambda e: errores.append(str(e)))
    page.add_init_script(VIS_SCRIPT)
    if reduced_motion:
        page.emulate_media(reduced_motion=reduced_motion)
    api = Api(page, caso)
    t0 = t0_de(caso)
    page.clock.install(time=t0)
    page.clock.pause_at(t0)
    page.goto(servidor)
    api.esperar(page, "estado", 1)
    asentar(page, avance_ms)
    if cerrar_aviso:
        cerrar_aviso_inicial(page)
    page.errores = errores
    return page, api


# --------------------------------------------------------------------------- AC-001

def test_ac001_mapa_y_red(servidor, nuevo_contexto, evidencia):
    caso = cargar("ac001")
    esp = caso["esperado"]
    evidencia.entrada({"caso": "reserved/ac001.json", "estado.red": ["r1", "r1", "r2"],
                       "red_r1": COMUN["red"]["r1"], "red_r2": COMUN["red"]["r2"]})
    evidencia.esperado("base pintada (5 trayectorias land); 2 consultas a /api/red; geometría r2 sustituye a r1")
    page, api = abrir(nuevo_contexto(), servidor, caso)

    geo = page.evaluate(JS_GEOMETRIA)
    assert geo is not None, "No existe [data-testid=mapa]"
    land_ok = {k: contiene_secuencia(geo["seqs"], numeros(d)[:6]) for k, d in esp["land"].items()}
    evidencia.obs("peticiones_base", api.cuenta["base"])
    evidencia.obs("land_pintada", land_ok)
    evidencia.obs("etiquetas_principales", [p["n"] for p in COMUN["base"]["principales"] if p["n"] in geo["texto"]])
    evidencia.obs("tras_1a_instantanea", {"peticiones_red": api.cuenta["red"],
                                           "r1_visible": contiene_segmento(geo["seqs"], esp["segmento_r1"])})

    turno(page, api, 2)
    asentar(page, 300)
    evidencia.obs("tras_2a_instantanea_peticiones_red", api.cuenta["red"])
    turno(page, api, 3)
    asentar(page, 300)
    page.wait_for_timeout(300)
    geo = page.evaluate(JS_GEOMETRIA)
    r1 = contiene_segmento(geo["seqs"], esp["segmento_r1"])
    r2 = [contiene_segmento(geo["seqs"], s) for s in esp["segmentos_r2"]]
    evidencia.obs("tras_3a_instantanea", {"peticiones_red": api.cuenta["red"], "urls_red": api.urls["red"],
                                           "r1_visible": r1, "r2_visible": r2})

    assert api.cuenta["base"] >= 1, "No se solicitó /api/base"
    assert all(land_ok.values()), f"Base no pintada por completo: {land_ok}"
    assert api.cuenta["red"] == esp["peticiones_red"], f"/api/red consultada {api.cuenta['red']} veces (se esperaban 2)"
    assert all(r2), f"La geometría r2 no está pintada: {r2}"
    assert not r1, "La geometría r1 sigue pintada tras recibir r2"


# --------------------------------------------------------------------------- AC-002

def test_ac002_actualizacion_visible_oculta(servidor, nuevo_contexto, evidencia):
    caso = cargar("ac002")
    evidencia.entrada({"caso": "reserved/ac002.json", "secuencia": "arranque; +20 s visible; oculto +40 s; visible"})
    evidencia.esperado({"turno_visible": 1, "turnos_ocultos": 0, "al_volver": ">=1 (inmediata)"})
    page, api = abrir(nuevo_contexto(), servidor, caso, avance_ms=0)
    page.wait_for_timeout(300)
    c0 = evidencia.obs("consultas_arranque", api.cuenta["estado"])

    page.clock.run_for(20_000)
    page.wait_for_timeout(500)
    c1 = api.cuenta["estado"]
    evidencia.obs("consultas_turno_visible", c1 - c0)

    set_visibilidad(page, "hidden")
    page.wait_for_timeout(200)
    page.clock.run_for(40_000)
    page.wait_for_timeout(600)
    c2 = api.cuenta["estado"]
    evidencia.obs("consultas_oculto_40s", c2 - c1)

    set_visibilidad(page, "visible")
    page.wait_for_timeout(300)
    page.clock.run_for(1_000)
    page.wait_for_timeout(500)
    c3 = api.cuenta["estado"]
    evidencia.obs("consultas_al_volver", c3 - c2)

    assert c0 == 1, f"Consultas al arrancar: {c0}"
    assert c1 - c0 == 1, f"Turno visible de 20 s: {c1 - c0} consultas (se esperaba 1)"
    assert c2 - c1 == 0, f"Con la pestaña oculta 40 s hubo {c2 - c1} consultas (se esperaban 0)"
    assert c3 - c2 >= 1, "No se consultó al volver a la pestaña"


# --------------------------------------------------------------------------- AC-003

def test_ac003_filtros_y_persistencia(servidor, nuevo_contexto, evidencia):
    caso = cargar("ac003")
    esp = caso["esperado"]
    evidencia.entrada({"caso": "reserved/ac003.json",
                       "trenes": [{k: tr[k] for k in ("n", "p", "des", "ret")} for tr in caso["estados"][0]["trenes"]],
                       "acciones": "dejar solo AVE; zona=cat; recargar"})
    evidencia.esperado(esp | {"tras_recarga": "solo AVE activo y zona cat"})
    ctx = nuevo_contexto()
    page, api = abrir(ctx, servidor, caso)
    evidencia.obs("inicial", {"marcadores": sorted(m["tren"] for m in marcadores(page)),
                              "filas": [f["tren"] for f in filas(page)]})

    tipos = page.get_by_test_id("filtro-tipo")
    for i in range(tipos.count()):
        b = tipos.nth(i)
        if b.get_attribute("data-tipo") != "ave" and b.is_enabled() and b.get_attribute("aria-pressed") == "true":
            b.click()
            asentar(page, 100)
    ave = page.locator('[data-testid="filtro-tipo"][data-tipo="ave"]')
    if ave.get_attribute("aria-pressed") != "true":
        ave.click()
        asentar(page, 100)
    asentar(page, 200)
    antes_zona = {"marcadores": sorted(m["tren"] for m in marcadores(page)),
                  "total_mapa": texto(page, "total-mapa"), "total_retrasos": texto(page, "total-retrasos")}
    evidencia.obs("solo_ave_zona_todo", antes_zona)

    page.get_by_test_id("zona").select_option("cat")
    asentar(page, 300)
    fl = filas(page)
    mk = marcadores(page)
    despues = {"marcadores": sorted(m["tren"] for m in mk), "total_mapa": texto(page, "total-mapa"),
               "total_retrasos": texto(page, "total-retrasos")}
    evidencia.obs("solo_ave_zona_cat", despues | {"filas": [(f["tren"], f["texto"]) for f in fl]})

    page.reload()
    api.esperar(page, "estado", 2)
    asentar(page, 300)
    cerrar_aviso_inicial(page)
    pres = {tipos.nth(i).get_attribute("data-tipo"): tipos.nth(i).get_attribute("aria-pressed")
            for i in range(tipos.count())}
    zona = page.get_by_test_id("zona").input_value()
    fl2 = filas(page)
    evidencia.obs("tras_recarga", {"aria_pressed": pres, "zona": zona, "filas": [f["tren"] for f in fl2],
                                   "marcadores": sorted(m["tren"] for m in marcadores(page))})

    assert [f["tren"] for f in fl] == esp["filas"], f"Filas: {[f['tren'] for f in fl]}"
    assert "15" in fl[0]["texto"], f"La fila no muestra +15: {fl[0]['texto']!r}"
    assert despues["marcadores"] == esp["marcadores"], f"Marcadores: {despues['marcadores']}"
    assert despues["total_retrasos"] == str(esp["total_retrasos"]), f"total-retrasos={despues['total_retrasos']}"
    assert despues["total_mapa"] == str(esp["total_mapa"]), f"total-mapa={despues['total_mapa']}"
    assert antes_zona == despues, f"INV-005: cambiar la zona alteró marcadores/totales: {antes_zona} -> {despues}"
    activos = sorted(k for k, v in pres.items() if v == "true")
    assert activos == ["ave"], f"Tipos activos tras recargar: {activos}"
    assert zona == "cat", f"Zona tras recargar: {zona}"
    assert [f["tren"] for f in fl2] == esp["filas"], "Tras recargar la lista no conserva el filtrado"


# --------------------------------------------------------------------------- AC-004

def test_ac004_umbrales_y_orden(servidor, nuevo_contexto, evidencia):
    caso = cargar("ac004")
    esp = caso["esperado"]
    evidencia.entrada({"caso": "reserved/ac004.json",
                       "trenes": {tr["n"]: tr["ret"] for tr in caso["estados"][0]["trenes"]}})
    evidencia.esperado(esp)
    page, api = abrir(nuevo_contexto(), servidor, caso)
    niveles = {m["tren"]: m["nivel"] for m in marcadores(page)}
    orden = [f["tren"] for f in filas(page)]
    evidencia.obs("niveles", niveles)
    evidencia.obs("filas", orden)
    assert niveles == esp["niveles"], f"Niveles: {niveles}"
    assert orden == esp["filas"], f"Orden de la lista: {orden}"


# --------------------------------------------------------------------------- AC-005

def test_ac005_ficha_y_medianoche(servidor, nuevo_contexto, evidencia):
    caso = cargar("ac005")
    esp = caso["esperado"]
    tr = caso["estados"][0]["trenes"][0]
    evidencia.entrada({"caso": "reserved/ac005.json", "tren": tr})
    evidencia.esperado(esp | {"tras_cerrar": "ficha oculta"})
    page, api = abrir(nuevo_contexto(), servidor, caso)
    vb0 = evidencia.obs("viewBox_inicial", view_box(page))
    evidencia.obs("ficha_visible_inicial", visible(page, "ficha"))

    fila = page.locator(f'[data-testid="fila-llegada"][data-tren="{esp["tren"]}"]')
    fila.focus()
    page.keyboard.press("Enter")
    asentar(page, 1500)
    vb = evidencia.obs("viewBox_tras_enter", view_box(page))
    ficha_vis = evidencia.obs("ficha_visible", visible(page, "ficha"))
    ficha_txt = evidencia.obs("ficha_texto", re.sub(r"\s+", " ", texto(page, "ficha") or ""))
    cx, cy = esp["centro"]
    centro = None
    if vb and len(vb) == 4:
        centro = [vb[0] + vb[2] / 2, vb[1] + vb[3] / 2]
    evidencia.obs("centro_viewBox", centro)

    page.get_by_test_id("cerrar-ficha").first.click()
    asentar(page, 300)
    tras = evidencia.obs("ficha_visible_tras_cerrar", visible(page, "ficha"))

    assert ficha_vis, "La ficha no se abrió con Enter"
    for t in esp["textos"]:
        assert t in ficha_txt, f"La ficha no contiene {t!r}: {ficha_txt!r}"
    assert centro is not None, "viewBox no legible"
    tol = max(15.0, 0.05 * vb[2])
    assert math.hypot(centro[0] - cx, centro[1] - cy) <= tol, \
        f"El mapa no se centró en ({cx},{cy}); centro del viewBox {centro} (tolerancia {tol:.1f})"
    assert not tras, "Cerrar no ocultó la ficha"


# --------------------------------------------------------------------------- AC-006

def _cabecera_tras_respuesta(page, evidencia, clave):
    """Lee la cabecera sin avanzar el reloj; solo si no hay texto avanza un fotograma."""
    page.wait_for_timeout(400)
    txt = texto(page, "cabecera") or ""
    if not txt:
        page.clock.run_for(16)
        page.wait_for_timeout(150)
        txt = texto(page, "cabecera") or ""
        evidencia.obs(f"{clave}_avance_extra_ms", 16)
    return evidencia.obs(clave, txt)


def test_ac006_frescura_180_181(servidor, nuevo_contexto, evidencia):
    caso = cargar("ac006")
    esp = caso["esperado"]
    evidencia.entrada({"caso": "reserved/ac006.json", "reloj_navegador": caso["t0"],
                       "consultas": [{"en": "T0", "hora": caso["estados"][0]["fuentes"]["renfe"]["hora"],
                                      "flotaHora": caso["estados"][0]["flotaHora"], "edad_s": 180},
                                     {"en": "T0+20 s", "hora": caso["estados"][1]["fuentes"]["renfe"]["hora"],
                                      "flotaHora": caso["estados"][1]["flotaHora"], "edad_s": 181}]})
    evidencia.esperado(esp)
    page, api = abrir(nuevo_contexto(), servidor, caso, avance_ms=0, cerrar_aviso=False)
    v1 = _cabecera_tras_respuesta(page, evidencia, "vista1")
    page.clock.run_for(20_000)
    api.esperar(page, "estado", 2)
    v2 = _cabecera_tras_respuesta(page, evidencia, "vista2")
    evidencia.obs("aviso_conexion_visible", visible(page, "aviso-conexion"))

    assert "en vivo" in norm(v1), f"Edad 180 s: no muestra en vivo: {v1!r}"
    assert "08:56" in v1, f"Edad 180 s: no muestra HH:MM de flotaHora (08:56): {v1!r}"
    assert "en vivo" not in norm(v2), f"Edad 181 s: sigue declarando en vivo: {v2!r}"
    assert "últimos datos" in norm(v2), f"Edad 181 s: no identifica últimos datos: {v2!r}"
    assert "08:58" in v2, f"Edad 181 s: no muestra HH:MM de flotaHora (08:58): {v2!r}"


def test_ac006_frescura_carga_181(servidor, nuevo_contexto, evidencia):
    caso = cargar("ac006b")
    esp = caso["esperado"]
    evidencia.entrada({"caso": "reserved/ac006b.json", "reloj_navegador": caso["t0"],
                       "hora": caso["estados"][0]["fuentes"]["renfe"]["hora"], "edad_s": 181})
    evidencia.esperado(esp)
    page, api = abrir(nuevo_contexto(), servidor, caso, avance_ms=0, cerrar_aviso=False)
    v = _cabecera_tras_respuesta(page, evidencia, "vista")
    assert "en vivo" not in norm(v), f"Edad 181 s: declara en vivo: {v!r}"
    assert "últimos datos" in norm(v), f"Edad 181 s: no identifica últimos datos: {v!r}"


# --------------------------------------------------------------------------- AC-007

def _posiciones(page):
    return {m["tren"]: (m["x"], m["y"]) for m in marcadores(page)}


def test_ac007_extrapolacion(servidor, nuevo_contexto, evidencia):
    caso = cargar("ac007")
    esp = caso["esperado"]
    evidencia.entrada({"caso": "reserved/ac007.json", "reloj": caso["t0"], "generado": caso["estados"][0]["generado"],
                       "trenes": {tr["n"]: {"x": tr["x"], "y": tr["y"], "vx": tr["vx"], "vy": tr["vy"],
                                            "dt_s": (caso["t0_ms"] - tr["ts"]) / 1000}
                                  for tr in caso["estados"][0]["trenes"]}})
    evidencia.esperado({"x": esp["x"], "y": esp["y"], "tolerancia": esp["tolerancia"]})
    page, api = abrir(nuevo_contexto(), servidor, caso, avance_ms=100)
    pos = evidencia.obs("posiciones", _posiciones(page))
    evidencia.obs("ms_transcurridos", page.evaluate("Date.now()") - caso["t0_ms"])
    for n, x in esp["x"].items():
        assert n in pos, f"Falta el marcador {n}"
        assert abs(pos[n][0] - x) <= esp["tolerancia"], f"Tren {n}: x={pos[n][0]} (esperado {x})"
        assert abs(pos[n][1] - esp["y"]) <= esp["tolerancia"], f"Tren {n}: y={pos[n][1]} (esperado {esp['y']})"


def test_ac007_extrapolacion_movimiento_reducido(servidor, nuevo_contexto, evidencia):
    caso = cargar("ac007")
    esp = caso["esperado"]
    evidencia.entrada({"caso": "reserved/ac007.json", "prefers-reduced-motion": "reduce"})
    evidencia.esperado({"x": esp["x_movimiento_reducido"], "y": esp["y"]})
    page, api = abrir(nuevo_contexto(), servidor, caso, reduced_motion="reduce", avance_ms=100)
    evidencia.obs("matchMedia_reduce", page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches"))
    pos = evidencia.obs("posiciones", _posiciones(page))
    for n, x in esp["x_movimiento_reducido"].items():
        assert n in pos, f"Falta el marcador {n}"
        assert abs(pos[n][0] - x) <= esp["tolerancia"], f"Tren {n}: x={pos[n][0]} (esperado {x})"
        assert abs(pos[n][1] - esp["y"]) <= esp["tolerancia"], f"Tren {n}: y={pos[n][1]}"


# --------------------------------------------------------------------------- AC-008

def test_ac008_aviso_inicial(servidor, nuevo_contexto, evidencia):
    caso = cargar("ac008")
    evidencia.entrada({"caso": "reserved/ac008.json", "localStorage": "vacío (contexto nuevo)",
                       "acciones": "abrir; marcar omitir-aviso; recargar"})
    evidencia.esperado(caso["esperado"])
    ctx = nuevo_contexto()
    page, api = abrir(ctx, servidor, caso, cerrar_aviso=False)
    v1 = evidencia.obs("visita1_aviso_visible", visible(page, "aviso-inicial"))
    page.get_by_test_id("omitir-aviso").first.check()
    asentar(page, 100)
    evidencia.obs("localStorage_claves", page.evaluate("Object.keys(localStorage)"))
    page.reload()
    api.esperar(page, "estado", 2)
    asentar(page, 300)
    v2 = evidencia.obs("visita2_aviso_visible", visible(page, "aviso-inicial"))
    assert v1, "El aviso inicial no aparece en la primera visita"
    assert not v2, "El aviso inicial sigue visible tras marcar omitir y recargar"


# --------------------------------------------------------------------------- AC-009

def test_ac009_caida_y_recuperacion(servidor, nuevo_contexto, evidencia):
    caso = cargar("ac009")
    esp = caso["esperado"]
    evidencia.entrada({"caso": "reserved/ac009.json", "secuencia": ["200 válida (T0)", "HTTP 503 (T0+20 s)",
                                                                       "200 fresca con posiciones nuevas (T0+40 s)"]})
    evidencia.esperado(esp)
    page, api = abrir(nuevo_contexto(), servidor, caso)
    p1 = evidencia.obs("posiciones_1", _posiciones(page))
    evidencia.obs("aviso_1", visible(page, "aviso-conexion"))

    turno(page, api, 2)
    asentar(page, 300)
    p2 = evidencia.obs("posiciones_tras_503", _posiciones(page))
    a2 = evidencia.obs("aviso_tras_503", visible(page, "aviso-conexion"))
    evidencia.obs("cabecera_tras_503", texto(page, "cabecera"))

    turno(page, api, 3)
    asentar(page, 300)
    p3 = evidencia.obs("posiciones_tras_recuperacion", _posiciones(page))
    a3 = evidencia.obs("aviso_tras_recuperacion", visible(page, "aviso-conexion"))
    c3 = evidencia.obs("cabecera_tras_recuperacion", texto(page, "cabecera"))

    def cerca(p, ref):
        return all(n in p and abs(p[n][0] - xy[0]) <= 0.5 and abs(p[n][1] - xy[1]) <= 0.5 for n, xy in ref.items())

    ref2 = {n: v for n, v in esp["tras_503"].items() if n != "aviso"}
    ref3 = {n: v for n, v in esp["tras_recuperacion"].items() if n not in ("aviso", "cabecera")}
    assert cerca(p2, ref2) and set(p2) == set(p1), f"El 503 no conservó las posiciones previas: {p2}"
    assert a2, "No se muestra el aviso de conexión tras el 503"
    assert cerca(p3, ref3), f"La recuperación no actualizó las posiciones: {p3}"
    assert not a3, "El aviso de conexión sigue visible tras la recuperación"
    assert "en vivo" in norm(c3), f"La cabecera no vuelve a en vivo: {c3!r}"


# --------------------------------------------------------------------------- AC-010

@pytest.mark.parametrize("ancho,iniciales", [(760, 6), (1280, 12)])
def test_ac010_filas_por_ancho(servidor, nuevo_contexto, evidencia, ancho, iniciales):
    caso = cargar("ac010")
    evidencia.entrada({"caso": "reserved/ac010.json", "ancho_px": ancho, "llegadas_retrasadas": 13, "zona": "todo"})
    evidencia.esperado({"filas_iniciales": iniciales, "filas_expandido": 13})
    page, api = abrir(nuevo_contexto(ancho=ancho), servidor, caso)
    evidencia.obs("innerWidth", page.evaluate("innerWidth"))
    n0 = evidencia.obs("filas_iniciales", len(filas(page)))
    page.get_by_test_id("expandir").first.click()
    asentar(page, 300)
    n1 = evidencia.obs("filas_expandido", len(filas(page)))
    assert n0 == iniciales, f"Ancho {ancho}: {n0} filas iniciales (se esperaban {iniciales})"
    assert n1 == 13, f"Ancho {ancho}: {n1} filas tras expandir (se esperaban 13)"


def test_ac010_indicador_central(servidor, nuevo_contexto, evidencia):
    caso = cargar("ac010b")
    evidencia.entrada({"caso": "reserved/ac010b.json", "retrasos": [0, 10]})
    evidencia.esperado({"mediana": "10"})
    page, api = abrir(nuevo_contexto(), servidor, caso)
    m = evidencia.obs("mediana", texto(page, "mediana"))
    evidencia.obs("total_mapa", texto(page, "total-mapa"))
    evidencia.obs("total_retrasos", texto(page, "total-retrasos"))
    assert m == "10", f"Indicador central: {m!r}"
