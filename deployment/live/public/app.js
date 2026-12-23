"use strict";
import { level, arrival, position, upperMedian, horaLocal, sinProvincia, createBaseLoader } from './rules.js';

// Vía libre: mapa en vivo y llegadas con retraso

if (new URLSearchParams(location.search).get("scope") === "rodalies") location.replace("/rodalies/");
const request = path => fetch(path, {signal:AbortSignal.timeout(16000)});
let sourceFailed = false;
const NS = "http://www.w3.org/2000/svg";
const $ = (id) => document.getElementById(id);
const svg = $("mapa");
const capa = { base: $("capaBase"), red: $("capaRed"), trenes: $("capaTrenes"), etiq: $("capaEtiq") };
const el = (t, a, p) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; };
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const guardado = { leer(k, d) { try { const v = localStorage.getItem("vialibre-spectra." + k); return v == null ? d : JSON.parse(v); } catch { return d; } }, poner(k, v) { try { localStorage.setItem("vialibre-spectra." + k, JSON.stringify(v)); } catch {} } };

// ---------- Tipos de tren (código de producto de Renfe) ----------
const TIPOS = [
  { id: "ave", nom: "AVE", prod: [2, 25] },
  { id: "avlo", nom: "Avlo", prod: [28] },
  { id: "avant", nom: "Avant", prod: [3] },
  { id: "alvia", nom: "Alvia", prod: [11] },
  { id: "ld", nom: "Euromed e Intercity", prod: [10, 13, 4, 5, 7, 8, 9, 24] },
  { id: "md", nom: "Media distancia y regionales", prod: [14, 15, 16, 18, 19, 20] },
  { id: "other", nom: "Sin clasificar", prod: [0] },
  { id: "iryo", nom: "Iryo", sinDatos: true },
  { id: "ouigo", nom: "Ouigo", sinDatos: true },
];
const NOM_PROD = { 2: "AVE", 25: "AVE", 28: "Avlo", 3: "Avant", 11: "Alvia", 10: "Euromed", 13: "Intercity", 4: "Talgo", 5: "Altaria", 7: "Diurno", 8: "Estrella", 9: "Tren Hotel", 24: "AV City", 14: "Andalucía Exprés", 15: "Catalunya Exprés", 16: "Media distancia", 18: "Regional", 19: "Regional Exprés", 20: "TRD" };
const tipoDe = (p) => TIPOS.find((t) => t.prod && t.prod.includes(p));
const savedTypes = guardado.leer("tipos", null);
const validTypes = TIPOS.filter(t => t.prod).map(t => t.id);
const activos = new Set(Array.isArray(savedTypes) ? savedTypes.filter(id => validTypes.includes(id)) : validTypes);

// ---------- Zonas para el filtro de llegadas (provincia de destino) ----------
const ZONAS = [
  { id: "todo", nom: "Toda España" },
  { id: "mad", nom: "Madrid", prov: ["MADRID"] },
  { id: "cat", nom: "Cataluña", prov: ["BARCELONA", "GIRONA", "GERONA", "LLEIDA", "LERIDA", "TARRAGONA"] },
  { id: "val", nom: "C. Valenciana", prov: ["VALENCIA", "ALICANTE", "CASTELLON"] },
  { id: "and", nom: "Andalucía", prov: ["SEVILLA", "MALAGA", "CORDOBA", "GRANADA", "CADIZ", "HUELVA", "JAEN", "ALMERIA"] },
  { id: "gal", nom: "Galicia", prov: ["CORUNA", "A CORUNA", "LUGO", "OURENSE", "ORENSE", "PONTEVEDRA"] },
  { id: "nor", nom: "Norte", prov: ["ASTURIAS", "CANTABRIA", "VIZCAYA", "BIZKAIA", "GUIPUZCOA", "GIPUZKOA", "ALAVA", "ARABA", "NAVARRA", "LEON", "BURGOS", "PALENCIA", "LA RIOJA", "RIOJA"] },
];
let zona = guardado.leer("zona", "todo");
if (!ZONAS.some(z => z.id === zona)) zona = "todo";
const normal = (s) => String(s || "").toUpperCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^A-Z ]/g, " ").replace(/\s+/g, " ").trim();
const enZona = (codEst) => { const z = ZONAS.find((z) => z.id === zona); if (!z || !z.prov) return true; const p = normal(D.est[codEst]?.prov); return z.prov.some((x) => p === x || p.endsWith(" " + x) || p.startsWith(x + " ")); };

// ---------- Utilidades ----------
const nivel = level;
// BR-046: mismos colores y nombres de nivel que Rodalies (variables de /shared/style.css)
const COL = { ok: "var(--verde)", leve: "var(--amarillo)", grave: "var(--naranja)", info: "var(--gris)" };
const CLASE = { ok: "normal", leve: "leve", grave: "grave", info: "desconocido" };
const addMin = arrival;
const durTxt = (m) => (m == null ? "sin dato de retraso" : m === 0 ? "En hora" : m < 0 ? `${-m} min adelantado` : `${m} min de retraso`);
const CORTOS = { "60000": "Madrid Atocha", "17000": "Madrid Chamartín", "18000": "Madrid Atocha", "10000": "Madrid Príncipe Pío", "71801": "Barcelona Sants", "79400": "Barcelona França", "03216": "València J. Sorolla", "65000": "València Nord", "51003": "Sevilla", "60911": "Alicante", "04040": "Zaragoza", "08223": "Vigo", "31412": "A Coruña", "15100": "León", "15211": "Oviedo", "11511": "San Sebastián", "04307": "Figueres", "87089": "Marsella", "87303": "Lyon", "03309": "Villena AV", "08240": "Medina AV", "60600": "Albacete", "03208": "Cuenca", "04007": "Guadalajara", "08004": "Segovia", "04104": "Camp de Tarragona", "50500": "Córdoba", "54413": "Málaga" };
const corto = (c) => c == null ? "Sin datos" : CORTOS[c] || (D.est[c]?.n || "estación " + c).split("/")[0].replace(/ - /g, " ").replace(/^(.{24}).+$/, "$1…");
const tramo = t => !t.sig ? "Sin parada indicada" : !t.ant ? "Parada indicada: " + corto(t.sig) : t.ant === t.sig ? "En " + corto(t.ant) : "Entre " + corto(t.ant) + " y " + corto(t.sig);

// ---------- Vista y zoom ----------
const esMovil = () => innerWidth <= 760;
const VB0 = () => esMovil() ? { x: 40, y: 10, w: 930, h: 840 } : { x: -90, y: -50, w: 1120, h: 920 };
let vb = VB0();
const zoomK = () => VB0().w / vb.w;
function upx() { const r = svg.getBoundingClientRect(); return Math.max(vb.w / r.width, vb.h / r.height) || 1; }
function aplicarVista() {
  const v = VB0(), minW = v.w / 64, maxW = v.w * 1.05;
  const k = Math.min(maxW, Math.max(minW, vb.w)) / vb.w;
  if (k !== 1) { const cx = vb.x + vb.w / 2, cy = vb.y + vb.h / 2; vb.w *= k; vb.h *= k; vb.x = cx - vb.w / 2; vb.y = cy - vb.h / 2; }
  const cx = Math.min(1150, Math.max(-150, vb.x + vb.w / 2)), cy = Math.min(1010, Math.max(-150, vb.y + vb.h / 2));
  vb.x = cx - vb.w / 2; vb.y = cy - vb.h / 2;
  svg.setAttribute("viewBox", `${vb.x} ${vb.y} ${vb.w} ${vb.h}`);
  pedirDibujo();
}
// Punto del mapa bajo unas coordenadas de pantalla
function aMapa(cx, cy) {
  const r = svg.getBoundingClientRect(), u = upx();
  const ox = (r.width - vb.w / u) / 2, oy = (r.height - vb.h / u) / 2;
  return { x: vb.x + (cx - r.left - ox) * u, y: vb.y + (cy - r.top - oy) * u };
}
function zoomEn(factor, cx, cy) {
  const r = svg.getBoundingClientRect();
  if (cx == null) { cx = r.left + r.width / 2; cy = r.top + r.height / 2; }
  const p = aMapa(cx, cy), v = VB0();
  const nw = Math.min(v.w * 1.05, Math.max(v.w / 64, vb.w / factor)), f = nw / vb.w;
  vb = { x: p.x - (p.x - vb.x) * f, y: p.y - (p.y - vb.y) * f, w: vb.w * f, h: vb.h * f };
  aplicarVista();
}
let animVista = null;
function irA(dest, ms = 450) {
  const ini = { ...vb }, t0 = performance.now();
  animVistaFin = t0 + ms;
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) ms = 0;
  cancelAnimationFrame(animVista);
  const paso = (t) => {
    const a = ms ? Math.min(1, (t - t0) / ms) : 1, e = a < .5 ? 2 * a * a : 1 - Math.pow(-2 * a + 2, 2) / 2;
    vb = { x: ini.x + (dest.x - ini.x) * e, y: ini.y + (dest.y - ini.y) * e, w: ini.w + (dest.w - ini.w) * e, h: ini.h + (dest.h - ini.h) * e };
    aplicarVista();
    if (a < 1) animVista = requestAnimationFrame(paso);
  };
  animVista = requestAnimationFrame(paso);
}
function centrarEn(x, y, k) { const v = VB0(), w = v.w / k, h = v.h / k; irA({ x: x - w / 2, y: y - h / 2, w, h }); }

$("zoom-mas").onclick = () => zoomEn(1.6);
$("zoom-menos").onclick = () => zoomEn(1 / 1.6);
$("zoom-reset").onclick = () => { siguiendo = null; irA(VB0()); };
svg.addEventListener("wheel", (e) => {
  e.preventDefault();
  const d = e.deltaMode === 1 ? e.deltaY * 16 : e.deltaY;
  zoomEn(Math.exp(-d * (e.ctrlKey ? 0.01 : 0.0022)), e.clientX, e.clientY);
}, { passive: false });
svg.addEventListener("dblclick", (e) => { e.preventDefault(); zoomEn(2, e.clientX, e.clientY); });
addEventListener("keydown", (e) => {
  if (e.target.closest("input, textarea, select")) return;
  if (e.key === "+" || e.key === "=") zoomEn(1.5);
  else if (e.key === "-" || e.key === "_") zoomEn(1 / 1.5);
  else if (e.key === "0") irA(VB0());
  else if (e.key === "Escape") seleccionar(null);
});

// Arrastre y pellizco
const punteros = new Map();
let gesto = null, movido = false;
svg.addEventListener("pointerdown", (e) => {
  punteros.set(e.pointerId, { x: e.clientX, y: e.clientY });
  movido = false;
  iniciarGesto();
});
function iniciarGesto() {
  const ps = [...punteros.values()];
  if (!ps.length) { gesto = null; return; }
  const c = { x: ps.reduce((a, p) => a + p.x, 0) / ps.length, y: ps.reduce((a, p) => a + p.y, 0) / ps.length };
  const dist = ps.length > 1 ? Math.hypot(ps[0].x - ps[1].x, ps[0].y - ps[1].y) : 0;
  gesto = { c, dist, vb: { ...vb }, u: upx(), n: ps.length };
}
svg.addEventListener("pointermove", (e) => {
  if (!punteros.has(e.pointerId) || !gesto) return;
  punteros.set(e.pointerId, { x: e.clientX, y: e.clientY });
  const ps = [...punteros.values()];
  if (ps.length !== gesto.n) return iniciarGesto();
  const c = { x: ps.reduce((a, p) => a + p.x, 0) / ps.length, y: ps.reduce((a, p) => a + p.y, 0) / ps.length };
  if (!movido && Math.hypot(c.x - gesto.c.x, c.y - gesto.c.y) > 4) { movido = true; siguiendo = null; try { svg.setPointerCapture(e.pointerId); } catch {} }
  svg.classList.toggle("arrastrando", movido);
  let { x, y, w, h } = gesto.vb;
  if (ps.length > 1 && gesto.dist > 0) {
    const d = Math.hypot(ps[0].x - ps[1].x, ps[0].y - ps[1].y);
    const v = VB0(), f = Math.min(v.w * 1.05, Math.max(v.w / 64, w * gesto.dist / d)) / w;
    const r = svg.getBoundingClientRect(), u = gesto.u, ox = (r.width - w / u) / 2, oy = (r.height - h / u) / 2;
    const px = x + (gesto.c.x - r.left - ox) * u, py = y + (gesto.c.y - r.top - oy) * u;
    x = px - (px - x) * f; y = py - (py - y) * f; w *= f; h *= f;
    movido = true;
    const u2 = gesto.u * f;
    vb = { x: x - (c.x - gesto.c.x) * u2, y: y - (c.y - gesto.c.y) * u2, w, h };
  } else {
    vb = { x: x - (c.x - gesto.c.x) * gesto.u, y: y - (c.y - gesto.c.y) * gesto.u, w, h };
  }
  aplicarVista();
});
const soltar = (e) => { punteros.delete(e.pointerId); svg.classList.remove("arrastrando"); iniciarGesto(); };
svg.addEventListener("pointerup", soltar);
svg.addEventListener("pointercancel", soltar);
svg.addEventListener("click", (e) => {
  if (movido) return;
  const g = e.target.closest("[data-n]");
  seleccionar(g ? g.dataset.n : null);
});
svg.addEventListener("keydown", (e) => {
  const g = e.target.closest('#capaTrenes [data-n]');
  if (!g || !['Enter', ' '].includes(e.key)) return;
  e.preventDefault();
  seleccionar(g.dataset.n, true);
});

// ---------- Datos ----------
let BASE = null, D = { trenes: [], est: {}, incidencias: [], fuentes: {} }, redVersion = null;
const nodos = new Map(); // n -> { g, x, y, tx, ty }
let seleccion = null;

const cargarBase = createBaseLoader(request, base => {
  const fragment = document.createDocumentFragment();
  for (const k of ["fra", "and", "mar", "prt"]) el("path", { d: base.land[k], fill: "var(--tierra2)", stroke: "var(--frontera)", "stroke-width": 1, "vector-effect": "non-scaling-stroke" }, fragment);
  el("path", { d: base.land.esp, fill: "var(--tierra)", stroke: "var(--frontera)", "stroke-width": 1.2, "vector-effect": "non-scaling-stroke" }, fragment);
  const linea = (pts) => pts.map((p, i) => (i ? "L" : "M") + p[0] + "," + p[1]).join("");
  el("path", { d: base.corr.map(linea).join(""), fill: "none", stroke: "var(--via)", "stroke-width": 3, "stroke-linejoin": "round", "stroke-linecap": "round", "vector-effect": "non-scaling-stroke" }, fragment);
  for (const p of base.principales) el("rect", { class: "ciudad", "data-x": p.x, "data-y": p.y, fill: "var(--via-av)" }, fragment);
  capa.base.replaceChildren(fragment);
  BASE = base;
  pedirDibujo();
});
async function cargarRed() {
  const r = await request("/api/red");
  if (!r.ok) throw new Error("Network HTTP " + r.status);
  const segs = await r.json();
  capa.red.innerHTML = "";
  el("path", { d: segs.map((s) => `M${s[0]},${s[1]}L${s[2]},${s[3]}`).join(""), fill: "none", stroke: "var(--via)", "stroke-width": 1.5, "stroke-linecap": "round", "vector-effect": "non-scaling-stroke" }, capa.red);
}

let updating = false;
async function actualizar() {
  if (updating) return;
  updating = true;
  // Independent of the live feed: a base-map failure is retried on the next refresh.
  cargarBase();
  try {
    const r = await request("/api/estado");
    if (!r.ok) throw new Error("HTTP " + r.status);
    const next = await r.json();
    if (next.simulado !== false || !Array.isArray(next.trenes) || !next.est || !next.fuentes) throw new Error("Invalid state");
    D = next; sourceFailed = false;
    if (D.generado) desfase = Date.parse(D.generado) - Date.now();
    if (D.red !== redVersion) { try { await cargarRed(); redVersion = D.red; } catch {} }
    pintarTodo();
  } catch (e) {
    sourceFailed = true;
    pintarTodo();
  } finally { updating = false; }
}

// ---------- Pintado ----------
const visibles = () => D.trenes.filter(t => { const tp=tipoDe(t.p); return tp && activos.has(tp.id); });
const age = ts => ts && Number.isFinite(ts) ? Math.max(0, Math.round((Date.now()-ts)/1000)) : null;
const stale = t => sourceFailed || age(t.ts)===null || age(t.ts)>180;
const observed = ts => {const a=age(ts); return a===null?'Sin hora de observación':(a<60?a+' s':Math.floor(a/60)+' min')+' de antigüedad';};
function pintarTodo() {
  pintarCabecera();
  pintarTipos();
  pintarTrenes();
  pintarLista();
  pintarFicha();
}

function pintarCabecera() {
  const f = D.fuentes.renfe || {}, delay = D.fuentes.retrasos || {}, hay = D.trenes.length > 0;
  const date = iso => iso ? new Date(iso).toLocaleString("es-ES", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit", timeZone: "Europe/Madrid" }) : "sin hora";
  const fresh = D.trenes.filter(t => !stale(t)).length, headerAge = age(Date.parse(f.hora)), hora = horaLocal(f.hora);
  const recent = !sourceFailed && f.ok && headerAge !== null && headerAge <= 180;
  const vivo = recent && fresh > 0, cargando = !sourceFailed && !D.generado;
  $("vivo").dataset.estado = cargando ? "cargando" : vivo ? "vivo" : sourceFailed && !hay ? "sinconexion" : "antiguo";
  $("hora").textContent = cargando ? "Conectando…"
    : sourceFailed ? (hay ? (hora ? "Sin conexión. Últimos datos de las " + hora : "Sin conexión. Se conservan los últimos datos.") : "Sin conexión. Aún no hay datos.")
    : vivo ? "En vivo · Renfe, datos de las " + hora
    : !hay ? "Renfe no publica posiciones ahora" : !hora ? "Renfe no indica la hora de las posiciones" : "Renfe no actualiza las posiciones. Últimos datos de las " + hora;
  $("avisoConexion").hidden = !sourceFailed;
  // BR-048: hora corregida (INV-017) y día del horario, siempre a la vista
  const horario = /^\d{8}$/.test(D.horarioFecha || "") ? D.horarioFecha.replace(/(....)(..)(..)/, "$1-$2-$3") : null;
  const nota = $("notaEstado");
  nota.hidden = !D.generado;
  nota.textContent = (f.horaPublicada ? "Hora de Renfe corregida · " : "") + (horario ? "Horario del " + horario : "Horario del día no disponible");
  nota.classList.toggle("atencion", !horario);
  $("leyendaAntiguo").hidden = !visibles().some(stale);
  $("avisoDatos").hidden = !D.datosAviso;
  $("avisoDatos").textContent = D.datosAviso || "";
  const filas = [["Posiciones publicadas", D.trenes.length], ["Recientes (3 min o menos)", fresh], ["Antiguas o sin hora", D.trenes.length - fresh],
    ["Sin GPS", D.sinPosicion || 0], ["Sin dato de retraso", D.sinRetraso || 0],
    ["Hora de las posiciones", date(f.hora) + (f.horaPublicada ? " (corregida)" : "")],
    ...(f.horaPublicada ? [["Hora publicada por Renfe", date(f.horaPublicada)]] : []),
    ["Hora de los retrasos", delay.ok ? date(delay.hora) : "no disponible"],
    ["Horario nacional", horario || "no disponible"], ["Datos de las estaciones", D.cartografiaFecha ? new Date(D.cartografiaFecha).toLocaleDateString("sv-SE", { timeZone: "Europe/Madrid" }) : "sin fecha"], ["Fuente", f.via || "Renfe"]];
  $("sourceDetails").innerHTML = D.generado ? filas.map(([k, v]) => `<dt>${k}</dt><dd>${esc(v)}</dd>`).join("") : "";
}

function pintarTipos() {
  const cuenta = (id) => D.trenes.filter((x) => tipoDe(x.p)?.id === id).length;
  const foco = document.activeElement?.closest?.("#chips [data-tipo]")?.dataset.tipo;
  $("chips").innerHTML = TIPOS.map((t) => t.sinDatos
    ? `<button type="button" class="chip" data-testid="filtro-tipo" data-tipo="${t.id}" aria-pressed="false" disabled title="${t.nom}: sin datos en esta aplicación">${t.nom} <small>sin datos</small></button>`
    : `<button type="button" class="chip" data-testid="filtro-tipo" data-tipo="${t.id}" aria-pressed="${activos.has(t.id)}">${t.nom} <small>${cuenta(t.id)}</small></button>`).join("");
  if (foco) $("chips").querySelector(`[data-tipo="${foco}"]`)?.focus({ preventScroll: true });
}
$("chips").addEventListener("click", (e) => {
  const b = e.target.closest("button[data-tipo]"); if (!b) return;
  const id = b.dataset.tipo;
  activos.has(id) ? activos.delete(id) : activos.add(id);
  guardado.poner("tipos", [...activos]);
  expandida = false;
  if (seleccion && !visibles().some((t) => t.n === seleccion)) seleccion = null;
  pintarTodo();
});

// Trenes con movimiento suave entre actualizaciones
let animTrenes = null;
function pintarTrenes() {
  const vis = visibles(), vivos = new Set(vis.map((t) => t.n));
  for (const [n, o] of nodos) if (!vivos.has(n)) { o.g.remove(); nodos.delete(n); }
  for (const t of vis) {
    let o = nodos.get(t.n);
    const nv = nivel(t.ret), md = tipoDe(t.p).id === "md";
    if (!o) {
      const g = el("g", { class: "marcador", "data-testid": "marcador", "data-n": t.n, role: "button", tabindex: "0" }, capa.trenes);
      el("circle", { r: md ? 4.2 : 5.6, stroke: "var(--fondo)", "stroke-width": 1.2 }, g);
      o = { g, x: t.x, y: t.y, x0: t.x, y0: t.y };
      nodos.set(t.n, o);
    }
    o.x0 = o.x; o.y0 = o.y; o.tx = t.x; o.ty = t.y; o.t = t;
    const c = o.g.firstChild;
    // BR-046: el GPS antiguo se distingue por la forma (contorno discontinuo), no solo por el color
    const viejo = stale(t);
    o.g.dataset.nivel = CLASE[nv]; o.g.dataset.antiguo = viejo;
    c.setAttribute("fill", COL[nv]);
    c.setAttribute("stroke", viejo ? "var(--txt)" : "var(--fondo)");
    c.setAttribute("stroke-width", viejo ? 1.8 : 1.2);
    c.setAttribute("stroke-dasharray", viejo ? "2 1.5" : "none");
    o.g.setAttribute("aria-label", `${(t.producto || NOM_PROD[t.p]) || "Tren"} ${t.number || t.n}, ${durTxt(t.ret)}${viejo ? ", GPS antiguo" : ""}`);
  }
  // los de alta velocidad por encima de los regionales y los más retrasados arriba del todo
  const esMd = (o) => (tipoDe(o.t.p).id === "md" ? 1 : 0);
  const focus = document.activeElement;
  [...nodos.values()].sort((a, b) => esMd(b) - esMd(a) || a.t.ret - b.t.ret).forEach((o) => capa.trenes.appendChild(o.g));
  if (focus?.isConnected && capa.trenes.contains(focus) && document.activeElement !== focus) focus.focus({preventScroll:true});
  const ahora = performance.now();
  for (const o of nodos.values()) { o.bx = o.x; o.by = o.y; o.b0 = ahora; }
  arrancarMovimiento();
}

// Posición estimada de cada tren en cada fotograma: último punto GPS + velocidad × tiempo transcurrido
let desfase = 0; // reloj del servidor menos reloj del navegador
const quieto = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
function objetivo(o, ahoraSrv) {
  return position(o.t, ahoraSrv, quieto());
}
let movimiento = null, ultimoEtiquetado = 0, siguiendo = null, animVistaFin = 0;
function arrancarMovimiento() {
  if (movimiento) return;
  const paso = (now) => {
    const ahoraSrv = Date.now() + desfase;
    for (const o of nodos.values()) {
      const [x, y] = [o.t.x, o.t.y];
      const a = 1, e = 1 - Math.pow(1 - a, 3);
      o.x = o.bx + (x - o.bx) * e; o.y = o.by + (y - o.by) * e;
      if (a >= 1) { o.bx = x; o.by = y; }
    }
    if (siguiendo && !gesto) {
      const o = nodos.get(siguiendo);
      if (!o) siguiendo = null;
      else if (!animVista || now - (animVistaFin || 0) > 0) {
        const cx = vb.x + vb.w / 2, cy = vb.y + vb.h / 2, dx = o.x - cx, dy = o.y - cy;
        if (Math.abs(dx) + Math.abs(dy) > vb.w * 0.002) { vb.x += dx * 0.08; vb.y += dy * 0.08; svg.setAttribute("viewBox", `${vb.x} ${vb.y} ${vb.w} ${vb.h}`); ultimoEtiquetado = 0; }
      }
    }
    if (now - ultimoEtiquetado > 500) { ultimoEtiquetado = now; dibujar(); } else mover();
    movimiento = document.hidden ? null : requestAnimationFrame(paso);
  };
  movimiento = requestAnimationFrame(paso);
}
document.addEventListener("visibilitychange", () => { if (!document.hidden) arrancarMovimiento(); });
// Solo desplaza puntos y etiquetas ya colocados (barato, cada fotograma)
let escalaActual = 1, uActual = 1;
function mover() {
  for (const o of nodos.values()) {
    const tr = `translate(${o.x.toFixed(2)},${o.y.toFixed(2)})`;
    o.g.setAttribute("transform", `${tr} scale(${escalaActual.toFixed(4)})`);
    if (o.etq && o.etq.isConnected) o.etq.setAttribute("transform", `${tr} scale(${uActual.toFixed(4)})`);
  }
  if (anillo && anillo.isConnected) { const o = nodos.get(seleccion); if (o) { anillo.setAttribute("cx", o.x); anillo.setAttribute("cy", o.y); } }
}
let anillo = null;

// Etiquetas y tamaños: se recalculan con cada cambio de zoom o de posición
let pedido = false;
function pedirDibujo() { if (!pedido) { pedido = true; requestAnimationFrame(() => { pedido = false; dibujar(); }); } }
function dibujar() {
  const u = upx(), k = zoomK(), movil = esMovil();
  const crece = movil ? 1.35 : 1;
  const escala = u * crece * Math.min(1.6, 1 + Math.log2(Math.max(1, k)) * 0.1);
  escalaActual = escala; uActual = u;
  for (const o of nodos.values()) o.g.setAttribute("transform", `translate(${o.x.toFixed(2)},${o.y.toFixed(2)}) scale(${escala.toFixed(4)})`);
  for (const r of capa.base.querySelectorAll("rect.ciudad")) { const s = 4 * u; r.setAttribute("x", r.dataset.x - s); r.setAttribute("y", r.dataset.y - s); r.setAttribute("width", 2 * s); r.setAttribute("height", 2 * s); }
  etiquetar(u, k, movil);
}

function etiquetar(u, k, movil) {
  capa.etiq.innerHTML = "";
  for (const o of nodos.values()) o.etq = null;
  anillo = null;
  if (!BASE) return;
  const r = svg.getBoundingClientRect();
  const enVista = (x, y) => x > vb.x - 20 * u && x < vb.x + vb.w + 20 * u && y > vb.y - 20 * u && y < vb.y + vb.h + 20 * u;
  const cajas = [];
  const sx = (x) => (x - vb.x) / u, sy = (y) => (y - vb.y) / u;
  const libre = (b) => !cajas.some((c) => !(b[2] < c[0] || b[0] > c[2] || b[3] < c[1] || b[1] > c[3]));
  // reserva los puntos de los trenes para que las etiquetas no los tapen
  for (const o of nodos.values()) if (enVista(o.x, o.y)) cajas.push([sx(o.x) - 3, sy(o.y) - 3, sx(o.x) + 3, sy(o.y) + 3]);
  // la leyenda y el zoom también ocupan sitio
  cajas.push(movil ? [0, r.height - 60, r.width, r.height] : [0, 0, 500, 56], [r.width - 72, 0, r.width, 150]);
  const fs = movil ? 13 : 12;
  // nombres de ciudades
  const ciudades = BASE.principales.slice(0, k < 1.5 ? (movil ? 8 : 18) : k < 3 ? 30 : 99);
  for (const p of ciudades) {
    if (!enVista(p.x, p.y)) continue;
    const w = p.n.length * fs * 0.6 + 4, x = sx(p.x) + 7, y = sy(p.y) + 4;
    const b = [x, y, x + w, y + fs + 3];
    if (!libre(b)) continue;
    cajas.push(b);
    const t = el("text", { x: p.x + 7 * u, y: p.y + (4 + fs) * u, "font-size": fs * u, fill: "var(--texto2)", stroke: "var(--fondo)", "stroke-width": 3 * u, "paint-order": "stroke" }, capa.etiq);
    t.textContent = p.n;
  }
  // con mucho zoom, también las estaciones por las que pasan los trenes
  if (k >= 6) for (const [c, e] of Object.entries(D.est)) {
    if (!enVista(e.x, e.y)) continue;
    const n = corto(c), w = n.length * 11 * 0.6 + 4, x = sx(e.x) + 6, y = sy(e.y) + 3;
    const b = [x, y, x + w, y + 14];
    el("rect", { x: e.x - 2.5 * u, y: e.y - 2.5 * u, width: 5 * u, height: 5 * u, fill: "var(--via-av)" }, capa.etiq);
    if (!libre(b)) continue;
    cajas.push(b);
    const t = el("text", { x: e.x + 6 * u, y: e.y + 14 * u, "font-size": 11 * u, fill: "var(--texto2)", stroke: "var(--fondo)", "stroke-width": 3 * u, "paint-order": "stroke" }, capa.etiq);
    t.textContent = n;
  }
  // etiquetas de trenes según el zoom
  const quien = (o) => {
    const t = o.t, md = tipoDe(t.p).id === "md";
    if (t.n === seleccion) return true;
    if (movil) return k >= 2.2 && (t.ret >= 5 || k >= 4) && (!md || k >= 4);
    if (k >= 3) return true;
    if (k >= 1.6) return !md;
    return !md && t.ret >= 5;
  };
  const cand = [...nodos.values()].filter((o) => enVista(o.x, o.y) && quien(o)).sort((a, b) => (b.t.n === seleccion) - (a.t.n === seleccion) || b.t.ret - a.t.ret);
  for (const o of cand) {
    const t = o.t, nv = nivel(t.ret);
    const txt = (t.number||t.n) + (t.ret >= 1 ? " +" + t.ret : "");
    const w = txt.length * 7.4 + 12, h = 19, x = sx(o.x), y = sy(o.y);
    const ops = [[8, -h - 6], [8, 6], [-w - 8, -h - 6], [-w - 8, 6], [8, -h * 2 - 10], [-w - 8, -h * 2 - 10], [8, h + 10], [-w - 8, h + 10]];
    let pos = null;
    for (const [dx, dy] of ops) { const b = [x + dx, y + dy, x + dx + w, y + dy + h]; if (libre(b)) { pos = [dx, dy]; cajas.push(b); break; } }
    if (!pos) { if (t.n !== seleccion) continue; pos = ops[0]; }
    const g = el("g", { class: "marcador", "data-n": t.n, transform: `translate(${o.x},${o.y}) scale(${u})` }, capa.etiq);
    o.etq = g;
    el("rect", { x: pos[0], y: pos[1], width: w, height: h, rx: 2, fill: "var(--fondo)", stroke: COL[nv], "stroke-dasharray": stale(t) ? "3 2" : "none", "stroke-width": t.n === seleccion ? 2.4 : 1.6 }, g);
    const tx = el("text", { x: pos[0] + 6, y: pos[1] + 13.5, "font-size": 12, fill: "var(--texto)" }, g);
    tx.textContent = t.number||t.n;
    if (t.ret >= 1) { const s = el("tspan", { fill: COL[nv], "font-weight": 700 }, tx); s.textContent = " +" + t.ret; }
  }
  // anillo del tren seleccionado
  const sel = seleccion && nodos.get(seleccion);
  if (sel) anillo = el("circle", { cx: sel.x, cy: sel.y, r: 12 * u, fill: "none", stroke: COL[nivel(sel.t.ret)], "stroke-width": 2 * u }, capa.etiq);
}

// ---------- Ficha del tren ----------
const ruta = t => t.routeConflict || !t.ori || !t.des ? "Itinerario no confirmado" : corto(t.ori) + " → " + corto(t.des);
function seleccionar(n, centrar = false) {
  seleccion = n;
  siguiendo = n;
  pintarFicha();
  pintarLista();
  if (n && centrar) { const o = nodos.get(n); if (o) centrarEn(o.x, o.y, Math.max(zoomK(), 3)); }
  pedirDibujo();
}
function pintarFicha() {
  const f = $("ficha");
  const t = seleccion && D.trenes.find((x) => x.n === seleccion);
  if (!t) { f.hidden = true; seleccion = null; return; }
  const cls = "ret-" + CLASE[nivel(t.ret)], fila = (k, v, c) => `<div class="fd${c ? " " + c : ""}"><dt>${k}</dt><dd>${esc(v)}</dd></div>`;
  $("ficha-tipo").textContent = t.producto || NOM_PROD[t.p] || "Sin clasificar";
  $("ficha-titulo").textContent = "Tren " + (t.number || t.n);
  $("ficha-ruta").textContent = ruta(t);
  $("ficha-datos").innerHTML = (t.routeConflict ? fila("Itinerario", "La parada publicada no coincide con el itinerario disponible.", "fd-ancha") : "")
    + fila("Retraso", durTxt(t.ret), cls) + fila("Velocidad", t.kmh == null ? "sin dato" : t.kmh < 4 ? "Parado" : Math.round(t.kmh) + " km/h")
    + (t.lleg ? fila("Llegada prevista", t.lleg) + fila("Llegada estimada", t.ret == null ? "sin dato" : addMin(t.lleg, Math.max(0, t.ret)), cls) : "")
    + fila("Situación", tramo(t), "fd-ancha")
    + (t.hs && t.ant !== t.sig ? fila("Próxima estación", corto(t.sig) + " · " + t.hs, "fd-ancha") : "")
    + fila("Último GPS", observed(t.ts) + (stale(t) ? " · antiguo" : "")) + fila("Dato del retraso", observed(t.retFecha))
    + (t.acc ? fila("Accesible", "Sí") : "");
  f.hidden = false;
}
$("cerrar-ficha").onclick = () => seleccionar(null);

// ---------- Lista de llegadas con retraso ----------
let expandida = false;
$("zona").replaceChildren(...ZONAS.map((z) => new Option(z.nom, z.id)));
$("zona").value = zona;
$("zona").addEventListener("change", (e) => { zona = e.target.value; guardado.poner("zona", zona); expandida = false; pintarLista(); });
function pintarLista() {
  const vis = visibles(), hay = D.trenes.length > 0;
  const ret = vis.filter((t) => t.ret >= 5 && enZona(t.des)).sort((a, b) => b.ret - a.ret);
  $("nTotal").textContent = vis.length;
  $("nRet").textContent = vis.filter((t) => t.ret >= 5).length;
  $("medio").textContent = vis.some(t => Number.isFinite(t.ret)) ? upperMedian(vis.map(t => t.ret)) : "—";
  const fuera = zona === "todo" ? 0 : vis.filter((t) => t.ret >= 5 && sinProvincia(D.est[t.des])).length;
  $("zonaNota").hidden = !fuera;
  $("zonaNota").textContent = fuera === 1 ? "1 tren con retraso no se puede situar en una zona: no consta la provincia de su destino." : `${fuera} trenes con retraso no se pueden situar en una zona: no consta la provincia de su destino.`;
  const N = expandida ? ret.length : (esMovil() ? 6 : 12);
  const foco = document.activeElement?.closest?.("#lista [data-n]")?.dataset.n;
  $("lista").innerHTML = ret.slice(0, N).map((t) => {
    const nv = CLASE[nivel(t.ret)];
    return `<li data-testid="fila-llegada" data-nivel="${nv}" class="fila ${nv}${t.n === seleccion ? " sel" : ""}" data-n="${esc(t.n)}" tabindex="0" role="button" aria-label="${esc(`${t.producto || NOM_PROD[t.p] || "Tren"} ${t.number || t.n}, ${ruta(t)}, ${durTxt(t.ret)}`)}">
      <div class="f-izq"><span class="f-dest">${esc(ruta(t))}</span>
      <span class="f-meta">${esc(`${t.producto || NOM_PROD[t.p] || "Tren"} ${t.number || t.n}`)}${t.lleg ? ` · ${esc(t.lleg)} → ${addMin(t.lleg, t.ret)}` : ""}</span>
      <span class="f-meta">${esc(tramo(t))}</span></div>
      <span class="f-ret">+${t.ret} min</span></li>`; }).join("");
  if (foco) [...$("lista").children].find((li) => li.dataset.n === foco)?.focus({ preventScroll: true });
  $("listaVacia").hidden = ret.length > 0;
  $("listaVacia").textContent = hay ? "No hay trenes con 5 min o más de retraso para esta selección." : "Esperando datos de trenes…";
  const mas = $("mas");
  mas.hidden = ret.length <= N;
  mas.textContent = `Ver las ${ret.length} llegadas`;
}
$("mas").onclick = () => { expandida = true; pintarLista(); };
$("lista").addEventListener("click", (e) => { const li = e.target.closest("li[data-n]"); if (li) { seleccionar(li.dataset.n, true); if (esMovil()) $("mapaWrap").scrollIntoView({ behavior: quieto() ? "auto" : "smooth" }); } });
$("lista").addEventListener("keydown", (e) => { const li = e.target.closest("li[data-n]"); if (li && ["Enter", " "].includes(e.key)) { e.preventDefault(); seleccionar(li.dataset.n, true); } });

// ---------- Arranque ----------
addEventListener("resize", () => { aplicarVista(); });
(async () => {
  pintarTodo();
  aplicarVista();
  await actualizar();
  setInterval(() => { if (!document.hidden) actualizar(); }, 20000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) actualizar(); });
})();

