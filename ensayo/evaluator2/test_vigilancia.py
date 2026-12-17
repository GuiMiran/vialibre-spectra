"""Pruebas de aceptación de caja negra, fase 2 (AC-012..AC-016): vigilancia de anomalías.

Reutiliza la infraestructura de la fase 1 (evaluator/test_acceptance.py), copiada aquí para no
importar ese módulo (pytest recogería sus pruebas): servidor estático propio, page.route sobre
/api/*, page.clock congelado en T0, visibilidad redefinida y registro de evidencias jsonl.

Selectores: HARNESS.md + specs-fase2/13-vigilancia.md («Selectores de arnés»).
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
EVIDENCE = Path(os.environ.get("EVAL_EVIDENCE", str(AQUI / "evidence.jsonl")))
TIMEOUT_MS = int(os.environ.get("EVAL_TIMEOUT_MS", "5000"))

BASE = {"land": {"esp": "M123,147 L857,93 L941,303 L897,623 L703,797 L303,817 L143,643 L93,383 Z",
                 "fra": "M503,-37 L977,-43 L957,77 L563,73 Z", "and": "M613,71 L637,71 L637,97 L613,97 Z",
                 "mar": "M183,837 L317,843 L297,897 L173,887 Z", "prt": "M41,203 L107,197 L117,637 L33,647 Z"},
        "corr": [[[203, 297], [477, 423], [817, 263]]], "principales": [{"n": "Puerto Alba", "x": 470, "y": 430}]}
RED = {"r1": [[211, 333, 377, 444], [377, 444, 555, 222]]}

OPERADOR = "Guardia A"
NOTA = "Parada técnica prevista"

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

JS_VISIBLE = "(sel) => { const el = document.querySelector(sel); return (" + JS_VISIBLE_EL + ")(el); }"

# Avisos: todos los [data-testid=aviso] del panel que no estén ocultos por [hidden]/display:none.
# Las evidencias se cuentan en el DOM del aviso (pueden estar plegadas en un <details>).
JS_AVISOS = """
() => {
  const vis = """ + JS_VISIBLE_EL + """;
  const panel = document.querySelector('[data-testid="panel-avisos"]');
  const raiz = panel || document;
  return Array.from(raiz.querySelectorAll('[data-testid="aviso"]')).filter(vis).map(el => ({
    tipo: el.getAttribute('data-tipo'), tren: el.getAttribute('data-tren'), estado: el.getAttribute('data-estado'),
    evidencias: el.querySelectorAll('[data-testid="evidencia"]').length,
    explicacion: ((el.querySelector('[data-testid="explicacion"]') || {}).textContent || '').replace(/\\s+/g, ' ').trim(),
    texto: (el.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 600)
  }));
}
"""

JS_MARCADORES = """
() => Array.from(document.querySelectorAll('[data-testid="marcador"]'))
  .filter(el => !el.closest('[hidden]') && (el.checkVisibility ? el.checkVisibility({visibilityProperty: true}) : true))
  .map(el => el.getAttribute('data-tren'))
"""

JS_FILAS = """
() => Array.from(document.querySelectorAll('[data-testid="fila-llegada"]'))
  .filter(el => !el.closest('[hidden]') && (el.checkVisibility ? el.checkVisibility({visibilityProperty: true}) : true))
  .map(el => el.getAttribute('data-tren'))
"""


# --------------------------------------------------------------------------- utilidades

def cargar(nombre):
    return json.loads((RESERVED / f"{nombre}.json").read_text(encoding="utf-8"))


def t0_de(caso):
    return datetime.fromtimestamp(caso["t0_ms"] / 1000, tz=timezone.utc)


def sin_tildes(s):
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn").casefold()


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
    PATRON = re.compile(r"^https?://[^/]+/api/(base|red|estado)/?(\?.*)?$")

    def __init__(self, page, caso):
        self.estados = caso["estados"]
        self.cuenta = {"base": 0, "red": 0, "estado": 0}
        page.route(self.PATRON, self._manejar)

    def _json(self, route, obj):
        route.fulfill(status=200, content_type="application/json; charset=utf-8",
                      headers={"Cache-Control": "no-store"}, body=json.dumps(obj, ensure_ascii=False))

    def _manejar(self, route, request):
        tipo = self.PATRON.match(request.url).group(1)
        k = self.cuenta[tipo]
        self.cuenta[tipo] += 1
        if tipo == "base":
            self._json(route, BASE)
        elif tipo == "red":
            self._json(route, RED["r1"])
        else:
            self._json(route, self.estados[min(k, len(self.estados) - 1)])

    def esperar(self, page, n, timeout=TIMEOUT_MS):
        fin = time.monotonic() + timeout / 1000
        while self.cuenta["estado"] < n:
            if time.monotonic() > fin:
                raise AssertionError(f"Se esperaban {n} peticiones a /api/estado; hubo {self.cuenta['estado']}")
            page.wait_for_timeout(25)


def asentar(page, ms=300, real_ms=150):
    page.wait_for_timeout(real_ms)
    if ms:
        page.clock.run_for(ms)
    page.wait_for_timeout(80)


def visible(page, testid):
    return page.evaluate(JS_VISIBLE, f'[data-testid="{testid}"]')


def texto(page, testid):
    loc = page.get_by_test_id(testid)
    return re.sub(r"\s+", " ", loc.first.text_content() or "").strip() if loc.count() else None


def cerrar_aviso_inicial(page):
    if visible(page, "aviso-inicial"):
        page.get_by_test_id("cerrar-aviso").first.click()
        asentar(page, 100)


def abrir_panel(page):
    """Si panel-avisos no está visible, intenta abrirlo con contador-avisos. Devuelve si quedó visible."""
    if not visible(page, "panel-avisos") and visible(page, "contador-avisos"):
        page.get_by_test_id("contador-avisos").first.click()
        asentar(page, 100)
    return visible(page, "panel-avisos")


def avisos(page):
    abrir_panel(page)
    return page.evaluate(JS_AVISOS)


def de(lista, tipo=None, tren=None):
    return [a for a in lista if (tipo is None or a["tipo"] == tipo) and (tren is None or a["tren"] == tren)]


def avanzar_hasta(page, api, k):
    """Avanza turnos de 20 s hasta que se haya servido la instantánea k (k-ésima consulta, 0-based)."""
    while api.cuenta["estado"] < k + 1:
        n = api.cuenta["estado"] + 1
        page.clock.run_for(20_000)
        api.esperar(page, n)
        asentar(page, 200)


def lista_y_totales(page):
    return {"filas": page.evaluate(JS_FILAS), "marcadores": sorted(page.evaluate(JS_MARCADORES)),
            "total_mapa": texto(page, "total-mapa"), "total_retrasos": texto(page, "total-retrasos"),
            "mediana": texto(page, "mediana")}


def fijar_operador(page):
    abrir_panel(page)
    op = page.get_by_test_id("operador").first
    op.fill(OPERADOR)
    op.press("Tab")
    asentar(page, 100)


def control(page, aviso_loc, testid):
    """Control `testid` del aviso: dentro del propio aviso o, si no hay, el del panel tras seleccionar el aviso."""
    dentro = aviso_loc.locator(f'[data-testid="{testid}"]')
    if dentro.count():
        return dentro.first
    aviso_loc.click()
    asentar(page, 200)
    abrir_panel(page)
    cands = page.locator(f'[data-testid="panel-avisos"] [data-testid="{testid}"]')
    if not cands.count():
        cands = page.get_by_test_id(testid)
    for i in range(cands.count()):
        if page.evaluate(JS_VISIBLE_EL, cands.nth(i).element_handle()):
            return cands.nth(i)
    return cands.first


def decidir(page, tipo, tren, decision, nota):
    loc = page.locator(f'[data-testid="panel-avisos"] [data-testid="aviso"][data-tipo="{tipo}"][data-tren="{tren}"]')
    if not loc.count():
        loc = page.locator(f'[data-testid="aviso"][data-tipo="{tipo}"][data-tren="{tren}"]')
    aviso_loc = loc.first
    control(page, aviso_loc, "nota").fill(nota)
    momento = page.evaluate("Date.now()")
    control(page, aviso_loc, decision).click()
    asentar(page, 200)
    return momento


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
    ctx = navegador.new_context(viewport={"width": 1280, "height": 900}, timezone_id="UTC", locale="es-ES",
                                accept_downloads=True)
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


def abrir(ctx, servidor, caso):
    page = ctx.new_page()
    errores = []
    page.on("pageerror", lambda e: errores.append(str(e)))
    page.add_init_script(VIS_SCRIPT)
    api = Api(page, caso)
    t0 = t0_de(caso)
    page.clock.install(time=t0)
    page.clock.pause_at(t0)
    page.goto(servidor)
    api.esperar(page, 1)
    asentar(page, 300)
    cerrar_aviso_inicial(page)
    page.errores = errores
    return page, api


def resumen_trenes(estado, nums):
    return [{k: t.get(k) for k in ("n", "p", "x", "y", "kmh", "ts", "ret")} for t in estado["trenes"] if t["n"] in nums]


# --------------------------------------------------------------------------- AC-012

def test_ac012_parado_fuera_de_estacion(servidor, contexto, evidencia):
    caso = cargar("ac012_014")
    esp = caso["esperado"]["ac012"]
    a = esp["aviso"]
    evidencia.entrada({"caso": "reserved/ac012_014.json (k=0..2)",
                       "instantaneas": [resumen_trenes(caso["estados"][k], {a["tren"], esp["sin_aviso"][0]})
                                        for k in range(3)],
                       "estaciones": {c: (e["n"], e["x"], e["y"]) for c, e in caso["estados"][0]["est"].items()}})
    evidencia.esperado({"avisos_parado": 1, "tren": a["tren"], "evidencias": 3,
                        "explicacion_cita": a["estacion_cercana"], "sin_aviso_para": esp["sin_aviso"],
                        "avisos_totales": 1})
    page, api = abrir(contexto, servidor, caso)
    avanzar_hasta(page, api, 2)
    lst = evidencia.obs("avisos", avisos(page))
    evidencia.obs("contador_avisos", texto(page, "contador-avisos"))
    evidencia.obs("errores_js", page.errores)

    parado = de(lst, "parado")
    assert len(parado) == 1, f"Se esperaba exactamente 1 aviso 'parado'; hay {len(parado)}: {lst}"
    assert parado[0]["tren"] == a["tren"], f"El aviso parado es del tren {parado[0]['tren']} (esperado {a['tren']})"
    assert parado[0]["evidencias"] == 3, f"Evidencias: {parado[0]['evidencias']} (esperadas 3)"
    assert sin_tildes(a["estacion_cercana"]) in sin_tildes(parado[0]["explicacion"]), \
        f"La explicación no cita la estación más cercana ({a['estacion_cercana']}): {parado[0]['explicacion']!r}"
    assert not de(lst, tren=esp["sin_aviso"][0]), f"El tren junto a estación tiene aviso: {de(lst, tren=esp['sin_aviso'][0])}"
    assert len(lst) == 1, f"Hay avisos adicionales no esperados: {lst}"


# --------------------------------------------------------------------------- AC-013

def test_ac013_salto_y_congelado(servidor, contexto, evidencia):
    caso = cargar("ac013")
    esp = caso["esperado"]
    c, d = esp["salto"]["tren"], esp["congelado"]["tren"]
    evidencia.entrada({"caso": "reserved/ac013.json",
                       "salto": [resumen_trenes(caso["estados"][k], {c}) for k in (0, 1)],
                       "congelado": {"tren": d, "ts": caso["estados"][0]["trenes"][1]["ts"], "kmh": 120,
                                     "generado": [caso["estados"][0]["generado"], caso["estados"][16]["generado"]]}})
    evidencia.esperado({"salto": c, "congelado": d})
    page, api = abrir(contexto, servidor, caso)
    avanzar_hasta(page, api, 1)
    l1 = evidencia.obs("avisos_tras_k1", avisos(page))
    avanzar_hasta(page, api, 15)
    evidencia.obs("avisos_tras_k15_300s", avisos(page))
    avanzar_hasta(page, api, 16)
    l16 = evidencia.obs("avisos_tras_k16_320s", avisos(page))
    evidencia.obs("errores_js", page.errores)

    assert len(de(l1, "salto", c)) == 1, f"Sin aviso de salto para {c} tras el salto: {l1}"
    assert len(de(l16, "salto", c)) == 1, f"El aviso de salto de {c} no consta (o se duplicó) en el registro: {l16}"
    assert len(de(l16, "congelado", d)) == 1, f"Sin aviso de posición congelada para {d} a los 320 s: {l16}"
    assert not de(l16, "salto", d) and not de(l16, "congelado", c), f"Tipos cruzados: {l16}"


# --------------------------------------------------------------------------- AC-014

def test_ac014_resolucion_y_no_duplicacion(servidor, contexto, evidencia):
    caso = cargar("ac012_014")
    esp = caso["esperado"]["ac014"]
    a = esp["tras_k5"]["tren"]
    evidencia.entrada({"caso": "reserved/ac012_014.json (k=0..5)",
                       "instantaneas_A": [resumen_trenes(caso["estados"][k], {a}) for k in range(6)]})
    evidencia.esperado(esp)
    page, api = abrir(contexto, servidor, caso)
    avanzar_hasta(page, api, 4)
    l4 = evidencia.obs("avisos_tras_k4", avisos(page))
    avanzar_hasta(page, api, 5)
    l5 = evidencia.obs("avisos_tras_k5_kmh60", avisos(page))
    evidencia.obs("errores_js", page.errores)

    p4, p5 = de(l4, "parado", a), de(l5, "parado", a)
    assert len(p4) == 1, f"Antes de resolver hay {len(p4)} avisos parado de {a} (esperado 1): {l4}"
    assert p4[0]["estado"] == "abierto", f"Antes de resolver el estado es {p4[0]['estado']!r}"
    assert len(p5) == 1, f"Tras kmh 60 hay {len(p5)} avisos parado de {a} (esperado 1, sin duplicar): {l5}"
    assert p5[0]["evidencias"] == 5, f"Evidencias acumuladas: {p5[0]['evidencias']} (esperadas 5)"
    assert p5[0]["estado"] == "resuelto", f"Estado tras desaparecer la condición: {p5[0]['estado']!r}"


# --------------------------------------------------------------------------- AC-015

def test_ac015_revision_humana(servidor, contexto, evidencia):
    caso = cargar("ac015")
    esp = caso["esperado"]
    a = esp["tren"]
    evidencia.entrada({"caso": "reserved/ac015.json", "aviso": f"parado de {a} abierto tras k=2",
                       "operador": OPERADOR, "decision": "descartar", "nota": NOTA, "despues": "recargar"})
    page, api = abrir(contexto, servidor, caso)
    avanzar_hasta(page, api, 2)
    antes = evidencia.obs("avisos_antes", avisos(page))
    assert de(antes, "parado", a) and de(antes, "parado", a)[0]["estado"] == "abierto", \
        f"Precondición: no hay aviso parado abierto para {a}: {antes}"

    fijar_operador(page)
    momento = decidir(page, "parado", a, "descartar", NOTA)
    hhmm = datetime.fromtimestamp(momento / 1000, tz=timezone.utc).strftime("%H:%M")
    evidencia.esperado({"tras_recarga": {"tren": a, "estado": "descartado", "operador": OPERADOR, "nota": NOTA,
                                         "hora_HHMM_UTC": hhmm},
                        "avisos_confirmados_o_descartados": 1})
    evidencia.obs("avisos_tras_decidir", avisos(page))

    n = api.cuenta["estado"]
    page.reload()
    api.esperar(page, n + 1)
    asentar(page, 300)
    cerrar_aviso_inicial(page)
    tras = evidencia.obs("avisos_tras_recarga", avisos(page))
    panel = evidencia.obs("panel_texto_tras_recarga", (texto(page, "panel-avisos") or "")[:1500])
    evidencia.obs("errores_js", page.errores)

    mio = de(tras, "parado", a)
    assert len(mio) == 1, f"Tras recargar hay {len(mio)} avisos parado de {a}: {tras}"
    assert mio[0]["estado"] == "descartado", f"Estado tras recargar: {mio[0]['estado']!r}"
    zona = mio[0]["texto"] + " " + panel
    assert OPERADOR in zona, f"No se muestra el operador {OPERADOR!r}"
    assert NOTA in zona, f"No se muestra la nota {NOTA!r}"
    assert hhmm in zona, f"No se muestra la hora de la decisión ({hhmm})"
    decididos = [x for x in tras if x["estado"] in ("confirmado", "descartado")]
    assert len(decididos) == 1, f"INV-008: hay {len(decididos)} avisos confirmados/descartados con 1 sola decisión: {decididos}"


# --------------------------------------------------------------------------- AC-016

def _clave(d, *nombres):
    for n in nombres:
        for k in d:
            if sin_tildes(k) == sin_tildes(n):
                return d[k]
    return None


def test_ac016_exportacion_y_limites(servidor, contexto, evidencia):
    caso = cargar("ac016")
    esp = caso["esperado"]
    ref = esp["lista_y_totales"]
    rev = esp["revision"]
    evidencia.entrada({"caso": "reserved/ac016.json", "trenes_k16": resumen_trenes(caso["estados"][16],
                                                                                   {t["n"] for t in caso["estados"][16]["trenes"]}),
                       "acciones": "k=0..16; operador Guardia A; descartar congelado de 33007 con nota; exportar"})
    evidencia.esperado({"lista_y_totales_sin_vigilante (BR-002..004, BR-009)": ref,
                        "json": "avisos[id,tipo,tren,estado,evidencias,explicacion] (parado/salto/congelado) y "
                                "revisiones[aviso,decision,operador,nota,hora] enlazadas a avisos",
                        "panel_sin": esp["prohibidas"]})
    page, api = abrir(contexto, servidor, caso)
    sin = evidencia.obs("lista_y_totales_k0", lista_y_totales(page))
    avanzar_hasta(page, api, 16)
    lst = evidencia.obs("avisos_k16", avisos(page))
    con = evidencia.obs("lista_y_totales_k16_con_avisos", lista_y_totales(page))

    fijar_operador(page)
    decidir(page, "congelado", rev["tren"], "descartar", rev["nota"])
    fin = evidencia.obs("lista_y_totales_tras_revision", lista_y_totales(page))

    abrir_panel(page)
    descarga = None
    with page.expect_download(timeout=TIMEOUT_MS) as info:
        page.get_by_test_id("exportar").first.click()
    descarga = info.value
    bruto = Path(descarga.path()).read_text(encoding="utf-8")
    evidencia.obs("fichero", descarga.suggested_filename)
    datos = json.loads(bruto)
    evidencia.obs("json_exportado", datos if len(bruto) < 20000 else bruto[:20000])
    panel = texto(page, "panel-avisos") or ""
    evidencia.obs("panel_texto", panel[:2000])
    evidencia.obs("aviso_limites", texto(page, "aviso-limites"))
    evidencia.obs("errores_js", page.errores)

    # Lista y totales idénticos a los de una ejecución sin vigilante (valores calculados desde los datos).
    claves = ["filas", "total_mapa", "total_retrasos", "mediana"]
    for nombre, obs in (("k0", sin), ("k16", con), ("tras_revision", fin)):
        assert {k: obs[k] for k in claves} == {k: ref[k] for k in claves}, \
            f"INV-007 ({nombre}): lista/totales {({k: obs[k] for k in claves})} != esperado {({k: ref[k] for k in claves})}"

    # JSON exportado
    assert isinstance(datos, dict), "El JSON exportado no es un objeto"
    av, rv = datos.get("avisos"), datos.get("revisiones")
    assert isinstance(av, list) and isinstance(rv, list), f"Faltan 'avisos' o 'revisiones' (claves: {list(datos)})"
    for x in av:
        for campo in ("id", "tipo", "tren", "estado", "evidencias"):
            assert _clave(x, campo) is not None, f"Aviso sin '{campo}': {x}"
        assert _clave(x, "explicación", "explicacion"), f"Aviso sin explicación: {x}"
        ev = _clave(x, "evidencias")
        assert isinstance(ev, list) and len(ev) >= 1, f"INV-006: aviso sin evidencias: {x}"
    tipos = {sin_tildes(str(_clave(x, "tipo"))): str(_clave(x, "tren")) for x in av}
    for t, n in esp["tipos_aviso"].items():
        assert any(t[:5] in k and v == n for k, v in tipos.items()), f"Falta aviso '{t}' del tren {n} en el JSON: {tipos}"
    ids = {str(_clave(x, "id")) for x in av}
    assert rv, "El JSON no contiene revisiones"
    for r in rv:
        for campo in ("aviso", "operador", "hora"):
            assert _clave(r, campo) is not None, f"Revisión sin '{campo}': {r}"
        assert _clave(r, "decisión", "decision") is not None, f"Revisión sin decisión: {r}"
        assert str(_clave(r, "aviso")) in ids, f"Revisión enlazada a aviso inexistente: {r}"
    assert any(_clave(r, "operador") == rev["operador"] and _clave(r, "nota") == rev["nota"]
               and "descart" in sin_tildes(str(_clave(r, "decisión", "decision"))) for r in rv), \
        f"No consta la revisión de {rev['operador']} con la nota: {rv}"
    revisados = {str(_clave(r, "aviso")) for r in rv}
    for x in av:
        if sin_tildes(str(_clave(x, "estado"))) in ("confirmado", "descartado"):
            assert str(_clave(x, "id")) in revisados, f"INV-008: aviso decidido sin revisión registrada: {x}"

    # Límites del texto
    for palabra in esp["prohibidas"]:
        assert palabra not in sin_tildes(panel), f"INV-009: el panel contiene «{palabra}»"
