/* Vía libre · Rodalies en vivo — adaptador GTFS-RT → contrato de la app (capa 14).
 * OP-007: `adaptar` es una función pura (sin DOM, sin red, sin reloj propio).
 * En el navegador, además, intercepta fetch('/api/base' | '/api/red' | '/api/estado') y
 * construye el contrato OP-001..OP-003 a partir de base-cat.json y del relé (OP-006).
 * Reglas: BR-021..BR-028, BR-030, INV-011, FR-006..FR-011, FR-014. Ver app/TRAZA.md.
 * Paquete 010 (capa 15): horario del día y retraso estimado, BR-032..BR-036, INV-013/014, FR-041..FR-044.
 * Paquete 011 (capa 15): retrasos incoherentes, BR-038, BR-039, INV-015, FR-046..FR-048.
 */
(function (raiz) {
  'use strict';

  var PRODUCTO = 30;                 // BR-023: «Rodalies»
  var VEL_MIN_S = 5, VEL_MAX_S = 180; // BR-025 / FR-009
  var KMH_MAX = 200;                 // BR-025
  var MEMORIA_MAX_MS = 15 * 60 * 1000; // vehículos no vistos en 15 min salen de la memoria (DUDAS F3-09)
  var RED_VERSION = 'rodalies-2026-12-17';
  var HORARIO_URL = 'https://raw.githubusercontent.com/GuiMiran/vialibre-spectra/datos-horario/horario-rodalies.json';   // BR-032
  var HORARIO_TTL_MS = 60 * 60 * 1000;      // BR-032: se reutiliza 1 h
  var HORARIO_GRACIA_MS = 1000;             // espera máxima del primer pintado por un horario en camino
  var HORARIO_REINTENTO_MS = 5 * 60 * 1000; // sin horario o de otro día: se vuelve a pedir como mucho cada 5 min (DUDAS P10-03)
  // Paquete 011: única tabla de umbrales de coherencia del retraso (minutos)
  var COHERENCIA = {
    margenFinViajeMin: 120,   // BR-038 / FR-046: llegada prevista > última programada del viaje + 120 min
    retrasoMaxMin: 240,       // BR-039 / FR-047: retraso > 240 min
    adelantoMaxMin: -30       // BR-039 / FR-047: retraso < −30 min
  };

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

  // Partes de fecha y hora en Europe/Madrid (capa 15)
  var fmtMadridFecha = null;
  function partesMadrid(ms) {
    if (!fmtMadridFecha) fmtMadridFecha = new Intl.DateTimeFormat('en-US', { timeZone: 'Europe/Madrid', hourCycle: 'h23',
      year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' });
    var o = {};
    fmtMadridFecha.formatToParts(new Date(ms)).forEach(function (p) { if (p.type !== 'literal') o[p.type] = Number(p.value); });
    if (o.hour === 24) o.hour = 0;
    return o;
  }
  // BR-033: fecha de hoy (AAAAMMDD) en Europe/Madrid
  function fechaMadrid(ms) {
    try {
      var o = partesMadrid(ms);
      return String(o.year) + (o.month < 10 ? '0' : '') + o.month + (o.day < 10 ? '0' : '') + o.day;
    } catch (e) { return null; }
  }
  // Desplazamiento real de Europe/Madrid respecto a UTC (ms) en un instante dado
  function desfaseMadrid(ms) {
    var o = partesMadrid(ms);
    var comoUtc = Date.UTC(o.year, o.month - 1, o.day, o.hour, o.minute, o.second);
    return comoUtc - Math.floor(ms / 1000) * 1000;
  }
  // BR-034: instante (ms UTC) de la medianoche Europe/Madrid de `fecha` (AAAAMMDD), con el desfase de ese día
  function medianocheMadrid(fecha) {
    var m = /^(\d{4})(\d{2})(\d{2})$/.exec(String(fecha == null ? '' : fecha));
    if (!m) return null;
    try {
      var guess = Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
      var t = guess - desfaseMadrid(guess);
      var t2 = guess - desfaseMadrid(t);      // segunda pasada por si el desfase cambia entre ambos instantes
      return t2;
    } catch (e) { return null; }
  }
  function fechaIso(fecha) {
    var m = /^(\d{4})(\d{2})(\d{2})$/.exec(String(fecha == null ? '' : fecha));
    return m ? m[1] + '-' + m[2] + '-' + m[3] : null;
  }

  /* ---------------- reglas puras ---------------- */

  // Glosario: línea = prefijo de la etiqueta antes del guion. BR-023: n = parte tras el guion.
  function partesEtiqueta(label) {
    var s = String(label == null ? '' : label).trim();
    var i = s.indexOf('-');
    if (i === -1) return { lin: s, n: s };
    return { lin: s.slice(0, i).trim(), n: s.slice(i + 1).trim() };
  }

  // BR-036 / FR-044: número de tren = dígitos del tripId tras el prefijo de servicio de 5 caracteres
  // (`5151V77528R4` → `77528`); si no hay, la parte numérica de la etiqueta tras la línea
  // (`R4-77528-PLATF.(1)` → `77528`); si tampoco, lo que haya tras la línea (BR-023, comportamiento previo).
  function numeroTren(tripId, et) {
    var m = /^.{5}(\d+)/.exec(String(tripId == null ? '' : tripId));
    if (m) return m[1];
    var d = /\d+/.exec(et.n || '');
    if (d) return d[0];
    return et.n;
  }

  // BR-033 / INV-013: el horario solo vale si su `fecha` es la de hoy en Europe/Madrid
  function horarioValido(horario, ahoraMs) {
    return !!(horario && horario.viajes && typeof horario.viajes === 'object' &&
      /^\d{8}$/.test(String(horario.fecha)) && String(horario.fecha) === fechaMadrid(ahoraMs));
  }

  // BR-034: estimación con el horario del día, o null si no se puede (sin horario válido, viaje, parada o hora).
  // Devuelve { min, incoherente }: `incoherente` aplica BR-038 / FR-046 (viaje ya terminado según el horario).
  function estimar(tu, horario, medianoche) {
    if (!horario || medianoche == null || !tu) return null;
    var tripId = tu.trip && tu.trip.tripId;
    var viaje = tripId != null ? horario.viajes[tripId] : null;
    if (!viaje) return null;
    var stu = Array.isArray(tu.stopTimeUpdate) ? tu.stopTimeUpdate[0] : null;
    if (!stu || stu.stopId == null) return null;
    var prog = entero(viaje[String(stu.stopId)]);
    var arr = stu.arrival ? entero(stu.arrival.time) : null;
    if (!num(prog) || !num(arr)) return null;
    var programadaS = medianoche / 1000 + prog;
    // BR-038: última llegada programada del viaje = el mayor horario de sus paradas
    var ultima = null;
    Object.keys(viaje).forEach(function (k) {
      var v = entero(viaje[k]);
      if (num(v) && (ultima === null || v > ultima)) ultima = v;
    });
    var ultimaS = medianoche / 1000 + ultima;
    return {
      min: Math.round((arr - programadaS) / 60),
      incoherente: arr - ultimaS > COHERENCIA.margenFinViajeMin * 60
    };
  }
  function retrasoEstimado(tu, horario, medianoche) {
    var e = estimar(tu, horario, medianoche);
    return e ? e.min : null;
  }

  // BR-039 / FR-047: tope absoluto sobre el retraso en minutos tal como se mostraría
  function fueraDeTope(min) {
    return min > COHERENCIA.retrasoMaxMin || min < COHERENCIA.adelantoMaxMin;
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
   * @param horario     horario del día (BR-032) o null/ausente; opcional, compatible con la firma anterior
   */
  function adaptar(posiciones, retrasos, estatico, anterior, ahoraMs, horario) {
    var st = estatico || {};
    var proy = st.proyeccion;
    var escalaKm = num(st.escalaKm) && st.escalaKm > 0 ? st.escalaKm : null;
    var estaciones = st.estaciones || {};
    var mem0 = (anterior && anterior.vehiculos) || {};
    var vehiculos = {};
    var ahora = num(ahoraMs) ? ahoraMs : 0;
    // BR-033 / INV-013: solo se estima con el horario de hoy
    var hValido = horarioValido(horario, ahora);
    var medianoche = hValido ? medianocheMadrid(horario.fecha) : null;
    var horarioFecha = horario && /^\d{8}$/.test(String(horario.fecha)) ? fechaIso(horario.fecha) : null;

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

      var t = { n: numeroTren(trip.tripId, et), p: PRODUCTO, lin: et.lin, x: x, y: y };
      if (num(ts)) t.ts = ts;
      var color = st.lineas && st.lineas[et.lin] && st.lineas[et.lin].color;
      if (color) t.color = color;

      // BR-024 / BR-035: manda el `delay` publicado; si falta, BR-034 con el horario del día.
      // BR-038 / BR-039 / FR-048: un retraso incoherente no se publica como `ret` (INV-015).
      var tu = trip.tripId != null ? porViaje[trip.tripId] : null;
      var delay = tu ? entero(tu.delay) : null;
      if (num(delay)) {
        var pub = Math.round(delay / 60);
        if (fueraDeTope(pub)) t.retIncoherente = true;            // BR-039
        else t.ret = pub;
      } else {
        var est10 = hValido ? estimar(tu, horario, medianoche) : null;
        if (est10 && (est10.incoherente || fueraDeTope(est10.min))) t.retIncoherente = true;   // BR-038 / BR-039
        else if (est10) { t.ret = est10.min; t.retEstimado = true; }
        else t.retDesconocido = true;                             // FR-043 / INV-011
      }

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
      horarioFecha: horarioFecha,                                // BR-033 / BR-037: día del horario cargado (AAAA-MM-DD) o null
      horarioValido: hValido,                                    // BR-033: es de hoy en Europe/Madrid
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
    numeroTren: numeroTren, fechaMadrid: fechaMadrid, medianocheMadrid: medianocheMadrid, horarioValido: horarioValido,
    retrasoEstimado: retrasoEstimado, COHERENCIA: COHERENCIA,
    HORARIO_URL: HORARIO_URL,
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
  if (!CFG.horario) CFG.horario = HORARIO_URL;                                    // BR-032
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

  /* BR-032 / FR-040: horario del día con caché de 1 h. Nunca bloquea el pintado de posiciones:
   * se pide en paralelo con el relé y se usa lo que haya cuando llegan los feeds (DUDAS P10-02). */
  var horario = { datos: null, t: 0, pidiendo: null, intento: 0 };
  function horarioAlDia(ahora) {
    var h = horario;
    if (!h.datos) return false;
    return ahora - h.t < HORARIO_TTL_MS && String(h.datos.fecha) === fechaMadrid(ahora);
  }
  function pedirHorario() {
    var ahora = Date.now();
    if (horario.pidiendo || horarioAlDia(ahora)) return horario.pidiendo;
    if (ahora - horario.intento < HORARIO_REINTENTO_MS) return null;
    horario.intento = ahora;
    horario.pidiendo = fetchOriginal(CFG.horario, { cache: 'no-cache' }).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    }).then(function (d) {
      if (!d || typeof d !== 'object' || !d.viajes || !/^\d{8}$/.test(String(d.fecha))) throw new Error('horario inválido');
      horario.datos = d; horario.t = Date.now();
    }).catch(function () {
      // Sin horario: se conserva el anterior (solo se usará si sigue siendo de hoy, INV-013)
    }).then(function () { horario.pidiendo = null; });
    return horario.pidiendo;
  }
  api.pedirHorario = pedirHorario;
  pedirHorario();   // se pide al cargar la página, en paralelo con la base estática

  function estadoVivo() {
    return cargarEstatico().then(function (st) {
      var espera = pedirHorario();
      var pos = leerRele('/posiciones');
      var ret = leerRele('/retrasos').catch(function () { return null; });   // OP-006 ERROR
      // Si el horario sigue en camino, se le da como mucho HORARIO_GRACIA_MS; si no llega, se pinta sin él.
      var hor = espera ? Promise.race([espera, new Promise(function (ok) { setTimeout(ok, HORARIO_GRACIA_MS); })]) : null;
      return Promise.all([pos, ret, hor]).then(function (fs) {
        var r = adaptar(fs[0], fs[1], st, memoria, Date.now(), horario.datos);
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
