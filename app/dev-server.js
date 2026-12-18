#!/usr/bin/env node
/* Servidor de desarrollo de Vía libre (sin dependencias).
 * Sirve app/ y simula /api/base, /api/red y /api/estado con los fixtures de ../ensayo/fixtures,
 * reescribiendo las marcas temporales al momento actual para que la app se vea «En vivo».
 *
 * Uso:  PORT=8080 ESCENARIO=vivo node dev-server.js
 * ESCENARIO: vivo (defecto) | r2 | caida | antiguo | fallo (HTTP 503) | ciclo | vigilancia
 *   ciclo = vivo, vivo, r2, r2, caida, fallo, vivo… (una instantánea por consulta)
 *   vigilancia = demo de la fase 2: instantáneas sintéticas sucesivas con reloj de servidor acelerado
 *     (VIG_PASO segundos de `generado` por consulta, 90 por defecto) en las que aparecen los cuatro
 *     tipos de aviso en unos 3 minutos reales: salto (~1 min), parado (~1:40), congelado (~2 min)
 *     y fuente caída prolongada (~3 min). El guion se repite cada 24 consultas.
 * Cambio en caliente: GET /__escenario?e=r2
 */
'use strict';
const http = require('http');
const fs = require('fs');
const path = require('path');

const PORT = parseInt(process.env.PORT || '8080', 10);
const RAIZ = __dirname;
const FIX = process.env.FIXTURES || path.join(__dirname, '..', 'ensayo', 'fixtures');
const GEO_FILE = path.join(__dirname, '..', 'ensayo', 'demo', 'sim-geo.js');
const RELE = String(process.env.RELE || 'https://vialibre-rele.guidomirandamercado.workers.dev').replace(/\/+$/, '');
const RUTAS_RELE = new Set(['/posiciones', '/retrasos', '/avisos']);
let escenario = process.env.ESCENARIO || 'vivo';
const CICLO = ['vivo', 'vivo', 'r2', 'r2', 'caida', 'fallo', 'vivo'];
let paso = 0;
let ultimaRed = 'r1';
const VIG_PASO = Math.max(10, parseInt(process.env.VIG_PASO || '90', 10)) * 1000;
const VIG_CICLO = 24;
let vig = null;   // { t0, k } reloj sintético del escenario vigilancia   // versión de red anunciada en la última instantánea servida

const TIPOS = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml', '.png': 'image/png', '.ico': 'image/x-icon', '.md': 'text/markdown; charset=utf-8'
};

function leerFixture(nombre) {
  return JSON.parse(fs.readFileSync(path.join(FIX, nombre), 'utf8'));
}

function leerGeografia() {
  const fuente = fs.readFileSync(GEO_FILE, 'utf8');
  const json = fuente.replace(/^window\.SIM_GEO=/, '').replace(/;\s*$/, '');
  return JSON.parse(json);
}

function redRealista(geo) {
  const porClave = {};
  Object.values(geo.est || {}).forEach((e) => { if (e && e.k) porClave[e.k] = e; });
  const corredores = [
    ['MAD','CRE','PTL','COR','SVQ'], ['MAD','CRE','PTL','COR','ANT','AGP'],
    ['MAD','GUA','CAL','ZAZ','LEI','TGC','BCN'], ['BCN','GRO','FIG'],
    ['MAD','CUE','VLC'], ['MAD','CUE','ALB','ALC'], ['MAD','CUE','ALB','MUR'],
    ['CHA','SEG','VLL','PAL','LEO','OVI','GIJ'], ['CHA','SEG','ZAM','OUR','SCQ','LCG'],
    ['CHA','SEG','ZAM','OUR','PON','VGO'], ['CHA','SEG','VLL','BUR','VIT','BIO'],
    ['CHA','VLL','BUR','VIT','SSE'], ['CHA','VLL','PAL','SDR'],
    ['BCN','TGC','CAS','VLC','ALC'], ['BCN','LEI','ZAZ','LOG','VIT','BIO'],
    ['ZAZ','PNA'], ['MAD','COR','ANT','GRX'], ['MAD','TOL'],
    ['CHA','AVI','SAL'], ['SVQ','CAD'], ['SVQ','HUV'], ['SVQ','ANT','GRX','ALM'],
    ['MAD','CAC','MER','BJZ'], ['LCG','SCQ','PON','VGO'], ['ZAZ','HUE'],
    ['VLC','TER','ZAZ'], ['COR','JAE']
  ];
  const segmentos = [];
  corredores.forEach((corredor) => {
    for (let i = 1; i < corredor.length; i++) {
      const a = porClave[corredor[i - 1]], b = porClave[corredor[i]];
      if (a && b) segmentos.push([a.x, a.y, b.x, b.y]);
    }
  });
  return segmentos;
}

function ajustarEstadoAlMapa(est, red) {
  if (!est || !Array.isArray(est.trenes)) return est;
  est.est = {};
  const geo = leerGeografia();
  Object.entries(geo.est || {}).forEach(([codigo, station]) => {
    if (!station || !Number.isFinite(station.x) || !Number.isFinite(station.y)) return;
    est.est[codigo] = { n: station.n, prov: station.prov, x: station.x, y: station.y };
  });
  est.trenes.forEach((tren) => {
    if (!Number.isFinite(tren.x) || !Number.isFinite(tren.y)) return;
    let mejor = null;
    red.forEach((segmento) => {
      const ax = segmento[0], ay = segmento[1], bx = segmento[2], by = segmento[3];
      const dx = bx - ax, dy = by - ay;
      const longitud2 = dx * dx + dy * dy;
      const factor = longitud2 ? Math.max(0, Math.min(1, ((tren.x - ax) * dx + (tren.y - ay) * dy) / longitud2)) : 0;
      const x = ax + dx * factor, y = ay + dy * factor;
      const distancia = Math.hypot(tren.x - x, tren.y - y);
      if (!mejor || distancia < mejor.distancia) mejor = { x, y, distancia };
    });
    if (mejor) { tren.x = Math.round(mejor.x * 10) / 10; tren.y = Math.round(mejor.y * 10) / 10; }
  });
  return est;
}

// Desplaza todas las marcas para que `generado` = ahora, conservando las antigüedades relativas.
function rejuvenecer(est) {
  const ahora = Date.now();
  const gen = Date.parse(est.generado);
  const delta = isFinite(gen) ? ahora - gen : 0;
  const mover = (iso) => { const t = Date.parse(iso); return isFinite(t) ? new Date(t + delta).toISOString() : iso; };
  est.generado = new Date(ahora).toISOString();
  if (est.fuentes && est.fuentes.renfe && est.fuentes.renfe.hora) est.fuentes.renfe.hora = mover(est.fuentes.renfe.hora);
  if (est.flotaHora) est.flotaHora = mover(est.flotaHora);
  (est.trenes || []).forEach((t) => { if (typeof t.ts === 'number') t.ts += delta; });
  return est;
}

// Escenario «vigilancia» (fase 2). Reloj del servidor sintético T = t0 + k·VIG_PASO.
// Los trenes de fondo del fixture quedan quietos, con ts fresco y velocidad ≥ 4 km/h, para que
// solo los tres trenes de guion produzcan avisos.
function estadoVigilancia() {
  if (!vig) vig = { t0: Date.now(), k: 0 };
  const k = vig.k++;
  const f = k % VIG_CICLO;
  const T = vig.t0 + k * VIG_PASO;
  const iso = (ms) => new Date(ms).toISOString();
  const est = leerFixture('estado-vivo.json');
  est.generado = iso(T);
  est.flotaHora = iso(T - 10000);
  const caida = f >= 2 && f <= 10;                       // BR-015: abre en f=9 (630 s > 600 s)
  est.fuentes = { renfe: { ok: !caida, hora: iso(T - 10000) } };
  est.trenes = est.trenes.map((t) => {
    const c = Object.assign({}, t);
    delete c.vx; delete c.vy;
    c.ts = T - 5000;
    if (typeof c.kmh === 'number' && c.kmh < 4) c.kmh = 60;
    return c;
  });
  // BR-012: parado a 50 u de Córdoba desde f=1; abre en f=5 (360 s ≥ 300 s, 5 ts); se resuelve en f=13.
  const parado = f >= 1 && f <= 12;
  est.trenes.push({ n: '04150', p: 2, x: 420, y: 680, ret: 12, ori: '60000', des: '51003', ant: '60000', sig: '50500',
    lleg: '12:40', kmh: parado ? 0 : 160, acc: 0, ts: T - 5000 });
  // BR-013: mismo ts desde f=2 con 150 km/h; abre en f=6 (360 s de reloj del servidor); se resuelve en f=15.
  const congelado = f >= 2 && f <= 14;
  const tsB = congelado ? vig.t0 + (k - f + 2) * VIG_PASO - 5000 : T - 5000;
  est.trenes.push({ n: '00733', p: 11, x: 600, y: 360, ret: 3, ori: '71801', des: '60000', ant: '70600', sig: '60000',
    lleg: '14:05', kmh: 150, acc: 0, ts: tsB });
  // BR-014: en f=3 salta 400 u en VIG_PASO s (4,4 u/s con 90 s); al reiniciar el guion vuelve a saltar.
  est.trenes.push({ n: '03190', p: 3, x: f < 3 ? 250 : 650, y: 260, ret: 6, ori: '13200', des: '71801', ant: '13200', sig: '70600',
    lleg: '13:20', kmh: 120, acc: 0, ts: T - 5000 });
  return est;
}

function enviar(res, code, cuerpo, tipo) {
  res.writeHead(code, { 'Content-Type': tipo || 'application/json; charset=utf-8', 'Cache-Control': 'no-store' });
  res.end(cuerpo);
}

async function rele(res, ruta) {
  if (!RUTAS_RELE.has(ruta)) return enviar(res, 404, JSON.stringify({ error: 'Ruta de relé desconocida' }));
  try {
    const upstream = await fetch(RELE + ruta, {
      headers: { Accept: 'application/json' },
      signal: AbortSignal.timeout(10000)
    });
    if (!upstream.ok) return enviar(res, 502, JSON.stringify({ error: 'El relé respondió ' + upstream.status }));
    enviar(res, 200, Buffer.from(await upstream.arrayBuffer()), 'application/json; charset=utf-8');
  } catch (err) {
    enviar(res, 502, JSON.stringify({ error: String(err && err.message || err) }));
  }
}

function estado(res) {
  let e = escenario;
  if (e === 'ciclo') { e = CICLO[paso % CICLO.length]; paso++; }
  if (e === 'fallo') return enviar(res, 503, JSON.stringify({ error: 'Servicio no disponible' }));
  if (e === 'vigilancia') { const ev = estadoVigilancia(); ultimaRed = String(ev.red); return enviar(res, 200, JSON.stringify(ev)); }
  const fichero = { vivo: 'estado-vivo.json', r2: 'estado-r2.json', caida: 'estado-caida.json', antiguo: 'estado-antiguo.json' }[e] || 'estado-vivo.json';
  const est = rejuvenecer(leerFixture(fichero));
  est.trenes.forEach((t) => { delete t.vx; delete t.vy; });
  const geo = leerGeografia();
  ajustarEstadoAlMapa(est, redRealista(geo));
  if (est.red) ultimaRed = String(est.red);
  enviar(res, 200, JSON.stringify(est));
}

const servidor = http.createServer((req, res) => {
  const url = new URL(req.url, 'http://localhost');
  const p = url.pathname;
  try {
    if (p === '/api/base') {
      const geo = leerGeografia();
      return enviar(res, 200, JSON.stringify({ land: geo.land, corr: [], principales: geo.principales }));
    }
    if (p === '/api/red') {
      const geo = leerGeografia();
      return enviar(res, 200, JSON.stringify(redRealista(geo)));
    }
    if (p === '/api/estado') return estado(res);
    if (p.startsWith('/rele/')) return rele(res, p.slice('/rele'.length));
    if (p === '/rodalies') {
      res.writeHead(302, { Location: '/rodalies/' });
      return res.end();
    }
    if (p === '/rodalies/') {
      return enviar(res, 200, fs.readFileSync(path.join(RAIZ, 'rodalies', 'index.html')), 'text/html; charset=utf-8');
    }
    if (p === '/__escenario') {
      const e = url.searchParams.get('e');
      if (e) { escenario = e; paso = 0; vig = null; }
      return enviar(res, 200, JSON.stringify({ escenario }));
    }
    // estáticos
    let rel = decodeURIComponent(p === '/' ? '/index.html' : p);
    const abs = path.normalize(path.join(RAIZ, rel));
    if (!abs.startsWith(RAIZ + path.sep)) return enviar(res, 403, 'Prohibido', 'text/plain');
    fs.readFile(abs, (err, datos) => {
      if (err) return enviar(res, 404, 'No encontrado', 'text/plain; charset=utf-8');
      enviar(res, 200, datos, TIPOS[path.extname(abs).toLowerCase()] || 'application/octet-stream');
    });
  } catch (err) {
    enviar(res, 500, JSON.stringify({ error: String(err && err.message || err) }));
  }
});

servidor.listen(PORT, () => {
  console.log('Vía libre (dev) en http://localhost:' + PORT + '  escenario=' + escenario);
});
