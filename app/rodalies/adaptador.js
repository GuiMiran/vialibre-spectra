/* Vía libre · Rodalies en vivo — adaptador GTFS-RT → contrato de la app (capa 14).
 * OP-007: `adaptar` es una función pura (sin DOM, sin red, sin reloj propio).
 * En el navegador, además, intercepta fetch('/api/base' | '/api/red' | '/api/estado') y
 * construye el contrato OP-001..OP-003 a partir de base-cat.json y del relé (OP-006).
 * Reglas: BR-021..BR-028, BR-030, INV-011, FR-006..FR-011, FR-014. Ver app/TRAZA.md.
 */
(function (raiz) {
  'use strict';

  var PRODUCTO = 30;                 // BR-023: «Rodalies»
  var VEL_MIN_S = 5, VEL_MAX_S = 180; // BR-025 / FR-009
  var KMH_MAX = 200;                 // BR-025
  var MEMORIA_MAX_MS = 15 * 60 * 1000; // vehículos no vistos en 15 min salen de la memoria (DUDAS F3-09)
  var RED_VERSION = 'rodalies-2026-12-17';

  function num(v) { return typeof v === 'number' && isFinite(v); }
  // GTFS-RT en JSON codifica los uint64 como cadena: se aceptan ambos.
  function entero(v) {
    if (num(v)) return v;
    if (typeof v === 'string' && /^\s*-?\d+(\.\d+)?\s*$/.test(v)) return Number(v);
    return null;
  }
  function r2(v) { return Math.round(v * 100) / 100; }
  function iso(ms) { return num(ms) ? new Date(ms).toISOString() : null; }

  // HH:MM en hora peninsular (BR-027)
  var fmtMadrid = null;
  function hhmmMadrid(ms) {
    try {
      if (!fmtMadrid) fmtMadrid = new Intl.DateTimeFormat('es-ES', { timeZone: 'Europe/Madrid', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
      var partes = fmtMadrid.formatToParts(new Date(ms));
      var h = '', m = '';
      partes.forEach(function (p) { if (p.type === 'hour') h = p.value; if (p.type === 'minute') m = p.value; });
      if (h.length === 1) h = '0' + h;
      if (h === '24') h = '00';
      return h + ':' + m;
    } catch (e) { return null; }
  }

  /* ---------------- reglas puras ---------------- */

  // Glosario: línea = prefijo de la etiqueta antes del guion. BR-023: n = parte tras el guion.
  function partesEtiqueta(label) {
    var s = String(label == null ? '' : label).trim();
    var i = s.indexOf('-');
    if (i === -1) return { lin: s, n: s };
    return { lin: s.slice(0, i).trim(), n: s.slice(i + 1).trim() };
  }

  // BR-021 / FR-006
  function esRodalies(lin, tripId) {
    return /^R/i.test(lin || '') || /^5150J/.test(String(tripId || ''));
  }

  // BR-022: Mercator de base-cat.json
  function proyectar(proy, lat, lon) {
    var esc = proy.escala, tx = proy.traslacion[0], ty = proy.traslacion[1];
    var l = lon * Math.PI / 180, f = lat * Math.PI / 180;
    return { x: esc * l + tx, y: ty - esc * Math.log(Math.tan(Math.PI / 4 + f / 2)) };
  }

  function entidades(feed) { return feed && Array.isArray(feed.entity) ? feed.entity : []; }

  /**
   * OP-007. Devuelve { estado, memoria } sin modificar las entradas.
   * @param posiciones  GTFS-RT JSON de /posiciones (obligatorio: si falla, no se llama)
   * @param retrasos    GTFS-RT JSON de /retrasos, o null si falló (OP-006 ERROR)
   * @param estatico    contenido de base-cat.json
   * @param anterior    memoria devuelta por la llamada anterior (o null)
   * @param ahoraMs     reloj del navegador (BR-026)
   */
  function adaptar(posiciones, retrasos, estatico, anterior, ahoraMs) {
    var st = estatico || {};
    var proy = st.proyeccion;
    var escalaKm = num(st.escalaKm) && st.escalaKm > 0 ? st.escalaKm : null;
    var estaciones = st.estaciones || {};
    var mem0 = (anterior && anterior.vehiculos) || {};
    var vehiculos = {};
    var ahora = num(ahoraMs) ? ahoraMs : 0;

    // tripId → tripUpdate (BR-024). Sin feed de retrasos, ninguno (OP-006 ERROR).
    var porViaje = {};
    entidades(retrasos).forEach(function (e) {
      var tu = e && e.tripUpdate;
      var id = tu && tu.trip && tu.trip.tripId;
      if (id != null && !porViaje[id]) porViaje[id] = tu;
    });

    // BR-027: estaciones con su provincia del IGN
    var est = {};
    Object.keys(estaciones).forEach(function (cod) {
      var e = estaciones[cod];
      if (!e || !num(e.x) || !num(e.y)) return;
      var o = { n: e.n, x: e.x, y: e.y };
      if (e.prov) o.prov = e.prov;
      est[cod] = o;
    });

    var trenes = [];
    var sinPosicion = 0;
    entidades(posiciones).forEach(function (e) {
      var v = e && e.vehicle;
      if (!v) return;
      var trip = v.trip || {};
      var desc = v.vehicle || {};
      var et = partesEtiqueta(desc.label != null ? desc.label : desc.id);
      if (!et.n) return;
      if (!esRodalies(et.lin, trip.tripId)) return;              // BR-021
      var pos = v.position;
      var lat = pos ? entero(pos.latitude) : null, lon = pos ? entero(pos.longitude) : null;
      if (!proy || !num(lat) || !num(lon)) { sinPosicion++; return; }   // BR-022
      var p = proyectar(proy, lat, lon);
      var x = r2(p.x), y = r2(p.y);
      var tsS = entero(v.timestamp);
      var ts = num(tsS) ? tsS * 1000 : null;                    // BR-026
      var estado = v.currentStatus;
      var parado = estado === 'STOPPED_AT' || estado === 1;

      var t = { n: et.n, p: PRODUCTO, lin: et.lin, x: x, y: y };
      if (num(ts)) t.ts = ts;
      var color = st.lineas && st.lineas[et.lin] && st.lineas[et.lin].color;
      if (color) t.color = color;

      // BR-024
      var tu = trip.tripId != null ? porViaje[trip.tripId] : null;
      var delay = tu ? entero(tu.delay) : null;
      if (num(delay)) t.ret = Math.round(delay / 60);
      else t.retDesconocido = true;

      // BR-027
      var stop = v.stopId != null ? String(v.stopId) : null;
      if (stop && stop !== '00000' && est[stop]) {
        t.sig = stop;
        if (parado) t.ant = stop;
        var stu = tu && Array.isArray(tu.stopTimeUpdate) ? tu.stopTimeUpdate[0] : null;
        var arr = stu && stu.arrival ? entero(stu.arrival.time) : null;
        if (stu && String(stu.stopId) === stop && num(arr)) {
          var hs = hhmmMadrid(arr * 1000);
          if (hs) t.hs = hs;
        }
      }

      // BR-025: memoria por vehículo (etiqueta). Se guarda la última observación y la anterior con ts distinto.
      var clave = desc.label != null ? String(desc.label) : String(desc.id);
      var m = mem0[clave];
      var obs = { x: x, y: y, ts: ts };
      var ult = m && m.ult, ant = m && m.ant;
      if (num(ts) && ult && num(ult.ts) && ult.ts !== ts) { ant = ult; ult = obs; }
      else if (!ult || !num(ult.ts) || !num(ts)) { ant = null; ult = obs; }
      // mismo ts: la observación ya está guardada; se conserva el par (ant, ult)
      vehiculos[clave] = { ult: ult, ant: ant || null, visto: ahora };

      if (parado) t.kmh = 0;
      else if (ant && escalaKm && num(ant.ts) && num(ult.ts)) {
        var dt = (ult.ts - ant.ts) / 1000;
        if (dt >= VEL_MIN_S && dt <= VEL_MAX_S) {
          var dx = ult.x - ant.x, dy = ult.y - ant.y;
          var kmh = (Math.hypot(dx, dy) / escalaKm) / (dt / 3600);
          if (kmh <= KMH_MAX) {
            t.kmh = Math.round(kmh * 10) / 10;
            t.vx = dx / dt; t.vy = dy / dt;
          }
        }
      }
      trenes.push(t);
    });

    // Vehículos que no han aparecido ahora se conservan un tiempo (pueden volver en la siguiente lectura).
    Object.keys(mem0).forEach(function (k) {
      if (vehiculos[k]) return;
      var m = mem0[k];
      if (m && num(m.visto) && ahora - m.visto <= MEMORIA_MAX_MS) vehiculos[k] = m;
    });

    var cab = posiciones && posiciones.header ? entero(posiciones.header.timestamp) : null;
    var hora = num(cab) ? iso(cab * 1000) : null;
    var estadoOut = {
      generado: iso(ahora),                                      // BR-026: desfase 0
      flotaHora: hora,
      fuentes: { renfe: { ok: true, hora: hora } },
      red: RED_VERSION,
      sinPosicion: sinPosicion,
      est: est,
      trenes: trenes
    };
    return { estado: estadoOut, memoria: { vehiculos: vehiculos } };
  }

  // OP-001 / OP-002 a partir de base-cat.json
  function base(estatico) {
    var st = estatico || {};
    return { land: st.land || {}, principales: st.principales || [], corr: [] };
  }
  function red(estatico) {
    var seg = [], colores = [];
    var lineas = (estatico && estatico.lineas) || {};
    Object.keys(lineas).forEach(function (lin) {
      var pts = lineas[lin].puntos || [];
      for (var i = 1; i < pts.length; i++) {
        var a = pts[i - 1], b = pts[i];
        if (!a || !b || !num(a[0]) || !num(a[1]) || !num(b[0]) || !num(b[1])) continue;
        seg.push([a[0], a[1], b[0], b[1]]);
        colores.push(lineas[lin].color || null);
      }
    });
    return { segmentos: seg, colores: colores };
  }

  var api = {
    adaptar: adaptar, base: base, red: red,
    proyectar: proyectar, esRodalies: esRodalies, partesEtiqueta: partesEtiqueta, hhmmMadrid: hhmmMadrid,
    PRODUCTO: PRODUCTO, RED_VERSION: RED_VERSION
  };

  if (typeof module !== 'undefined' && module.exports) { module.exports = api; return; }
  raiz.AdaptadorRodalies = api;

  /* ---------------- navegador: configuración e intercepción de fetch ---------------- */

  var CFG = raiz.VIALIBRE_CONFIG = raiz.VIALIBRE_CONFIG || {};
  CFG.modo = 'rodalies';                                                  // BR-029
  var hostLocal = location.hostname === 'localhost' || location.hostname === '127.0.0.1';
  if (!CFG.rele) CFG.rele = hostLocal ? location.origin + '/rele' : 'https://vialibre-rele.guidomirandamercado.workers.dev';   // FR-014 / FR-017
  CFG.rele = String(CFG.rele).replace(/\/+$/, '');
  if (!CFG.textoVivo) CFG.textoVivo = 'En vivo · Renfe Rodalies, datos de las ';   // BR-028
  if (!CFG.textoAntiguo) CFG.textoAntiguo = 'Renfe no responde. Últimos datos de las ';
  if (!CFG.umbralesKm) CFG.umbralesKm = { distEstacion: 0.3, velSalto: 0.15 };      // BR-030

  var guion = document.currentScript && document.currentScript.src;
  var urlBase = new URL('data/base-cat.json', guion || location.href).href;
  var fetchOriginal = raiz.fetch.bind(raiz);
  var estaticoP = null;
  var memoria = null;

  function cargarEstatico() {
    if (!estaticoP) {
      estaticoP = fetchOriginal(urlBase).then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      }).then(function (st) {
        if (num(st.escalaKm)) CFG.escalaKm = st.escalaKm;
        var rr = red(st);
        CFG.coloresRed = rr.colores;
        st._red = rr.segmentos;
        var col = {};
        Object.keys(st.lineas || {}).forEach(function (l) { col[l] = st.lineas[l].color; });
        CFG.coloresLinea = col;
        return st;
      });
      estaticoP.catch(function () { estaticoP = null; });   // se reintenta en la siguiente petición
    }
    return estaticoP;
  }

  api.cargarEstatico = cargarEstatico;

  function responder(obj, status) {
    return new Response(JSON.stringify(obj), { status: status || 200, headers: { 'Content-Type': 'application/json' } });
  }
  function error(status, motivo) { return responder({ error: motivo }, status); }

  function leerRele(ruta) {
    return fetchOriginal(CFG.rele + ruta).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    });
  }

  function estadoVivo() {
    return cargarEstatico().then(function (st) {
      var pos = leerRele('/posiciones');
      var ret = leerRele('/retrasos').catch(function () { return null; });   // OP-006 ERROR
      return Promise.all([pos, ret]).then(function (fs) {
        var r = adaptar(fs[0], fs[1], st, memoria, Date.now());
        memoria = r.memoria;
        return responder(r.estado);
      }, function () { return error(502, 'El relé de datos no responde'); });   // BR-028 / BR-005
    }, function () { return error(502, 'No se pudo cargar la base estática'); });
  }

  raiz.fetch = function (url, opts) {
    var u = typeof url === 'string' ? url : (url && url.url) || '';
    var ruta = u.replace(/^https?:\/\/[^/]+/, '').split('?')[0];
    if (ruta === '/api/base') return cargarEstatico().then(function (st) { return responder(base(st)); }, function () { return error(502, 'base'); });
    if (ruta === '/api/red') return cargarEstatico().then(function (st) { return responder(st._red); }, function () { return error(502, 'red'); });
    if (ruta === '/api/estado') return estadoVivo();
    return fetchOriginal(url, opts);
  };
})(typeof window !== 'undefined' ? window : this);
