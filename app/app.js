/* Vía libre — reconstrucción a partir de specs (capas 00–11).
 * HTML/CSS/JS vanilla + SVG. Sin dependencias.
 * Referencias a reglas: BR-xxx, INV-xxx, POL-xxx, OP-xxx (ver TRAZA.md).
 */
(function () {
  'use strict';

  /* ===================== Constantes ===================== */

  var SVGNS = 'http://www.w3.org/2000/svg';
  var INTERVALO_MS = 20000;           // BR-005
  var EDAD_MAX_S = 180;               // BR-005 / Glosario «Fuente fresca»
  var DT_MAX_S = 60;                  // BR-007 / INV-002
  var BREAK_PX = 760;                 // BR-003 / BR-010
  var VB_ESCRITORIO = { x: -90, y: -50, w: 1120, h: 920 };   // BR-010
  var VB_MOVIL = { x: 40, y: 10, w: 930, h: 840 };           // BR-010
  // Fase 3 (capa 14): configuración opcional de la página. Sin ella, todo es como en las fases 1–2 (BR-029).
  var CFG = window.VIALIBRE_CONFIG || null;
  var RODALIES = !!(CFG && CFG.modo === 'rodalies');
  var CLAVE = RODALIES ? 'vialibre.rodalies.' : 'vialibre.';   // prefijo de localStorage (BR-008; DUDAS F3-05)

  // BR-004: tipos de producto → filtro (modo Rodalies: solo `rod`, p = 30; BR-023, BR-029)
  var TIPOS = RODALIES ? [{ id: 'rod', nombre: 'Rodalies', prods: [30] }] : [
    { id: 'ave',   nombre: 'AVE',                 prods: [2, 25] },
    { id: 'avlo',  nombre: 'Avlo',                prods: [28] },
    { id: 'avant', nombre: 'Avant',               prods: [3] },
    { id: 'alvia', nombre: 'Alvia',               prods: [11] },
    { id: 'ld',    nombre: 'Euromed e Intercity', prods: [10, 13, 4, 5, 7, 8, 9, 24] },
    { id: 'md',    nombre: 'Media distancia',     prods: [14, 15, 16, 18, 19, 20] },
    { id: 'iryo',  nombre: 'Iryo',                prods: [], sinDatos: true },
    { id: 'ouigo', nombre: 'Ouigo',               prods: [], sinDatos: true }
  ];
  function txtCfg(k, def) { return CFG && typeof CFG[k] === 'string' ? CFG[k] : def; }
  var SOPORTADOS = TIPOS.filter(function (t) { return !t.sinDatos; }).map(function (t) { return t.id; });
  var TIPO_POR_PROD = {};
  TIPOS.forEach(function (t) { t.prods.forEach(function (p) { TIPO_POR_PROD[p] = t; }); });

  // Nombre comercial más preciso para la ficha
  var NOMBRE_PROD = { 2: 'AVE', 25: 'AVE', 28: 'Avlo', 3: 'Avant', 11: 'Alvia', 10: 'Euromed' };
  if (RODALIES) NOMBRE_PROD[30] = 'Rodalies';

  // POL-002: zonas
  var ZONAS = {
    todo: null,
    mad: ['MADRID'],
    cat: ['BARCELONA', 'GIRONA', 'LLEIDA', 'TARRAGONA'],
    val: ['VALENCIA', 'ALICANTE', 'CASTELLON'],
    and: ['ALMERIA', 'CADIZ', 'CORDOBA', 'GRANADA', 'HUELVA', 'JAEN', 'MALAGA', 'SEVILLA'],
    gal: ['A CORUNA', 'LUGO', 'OURENSE', 'PONTEVEDRA'],
    norte: ['ASTURIAS', 'CANTABRIA', 'ALAVA', 'ARABA', 'BIZKAIA', 'VIZCAYA', 'GIPUZKOA', 'GUIPUZCOA',
      'NAVARRA', 'LEON', 'BURGOS', 'PALENCIA', 'LA RIOJA']
  };

  /* ===================== Estado ===================== */

  var S = {
    base: null,
    red: null,              // segmentos vigentes
    redVersion: null,       // última versión detectada (POL-005)
    redPedida: null,
    snap: null,             // última instantánea válida
    trenes: [],             // trenes de la instantánea
    desfase: 0,             // BR-007
    falloConexion: false,   // EVT-003
    seq: 0, seqAplicada: 0,
    activos: SOPORTADOS.slice(),
    zona: 'todo',
    expandida: false,
    sel: null,              // número de tren seleccionado
    vbBase: null,
    vb: null,
    reducido: false,
    // Fase 2 (13-vigilancia): estado del vigilante. El historial vive solo en memoria (BR-011);
    // el registro de avisos y revisiones persiste en localStorage (BR-019).
    vig: { historial: null, registro: null, sel: null, correccion: {} },
    conAviso: {}            // n → true si el tren tiene algún aviso abierto (EVT-006/007)
  };

  /* ===================== Utilidades ===================== */

  function $(sel) { return document.querySelector(sel); }
  function tid(id) { return document.querySelector('[data-testid="' + id + '"]'); }
  function el(tag, attrs, txt) {
    var e = document.createElement(tag);
    if (attrs) for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (txt != null) e.textContent = txt;
    return e;
  }
  function sv(tag, attrs) {
    var e = document.createElementNS(SVGNS, tag);
    if (attrs) for (var k in attrs) e.setAttribute(k, attrs[k]);
    return e;
  }
  function num(v) { return typeof v === 'number' && isFinite(v); }
  function r2(v) { return Math.round(v * 100) / 100; }
  function pad(n) { return (n < 10 ? '0' : '') + n; }

  function leer(clave) {
    try { return window.localStorage.getItem(CLAVE + clave); } catch (e) { return null; }
  }
  function guardar(clave, valor) {   // BR-008: fallos de almacenamiento tolerados
    try { window.localStorage.setItem(CLAVE + clave, valor); } catch (e) { /* tolerado */ }
  }

  /* ===================== Reglas de dominio (SK-002) ===================== */

  // POL-001 / BR-002
  function nivel(ret) {
    var r = num(ret) ? ret : 0;
    if (r >= 15) return 'grave';
    if (r >= 5) return 'leve';
    return 'normal';
  }

  // BR-024 / BR-029: nivel `desconocido` solo en modo Rodalies.
  // BR-039 / FR-048 / INV-015: un retraso incoherente se trata como desconocido.
  function incoherente(t) { return RODALIES && !!t.retIncoherente; }
  function sinRet(t) { return RODALIES && (!!t.retDesconocido || !!t.retIncoherente); }
  function nivelTren(t) { return sinRet(t) ? 'desconocido' : nivel(t.ret); }
  function durTren(t) {
    if (incoherente(t)) return 'dato incoherente del feed';   // FR-049
    return sinRet(t) ? 'sin dato de retraso' : durTxt(t.ret);
  }

  // BR-002
  function durTxt(ret) {
    if (!num(ret) || ret === 0) return 'En hora';
    if (ret < 0) return Math.abs(ret) + ' min adelantado';
    return ret + ' min de retraso';
  }

  function tipoDe(t) { return TIPO_POR_PROD[t.p] || null; }       // BR-004
  function esActivo(t) {
    var tp = tipoDe(t);
    return !!tp && S.activos.indexOf(tp.id) !== -1;
  }

  // POL-002
  function normalizar(s) {
    return String(s || '')
      .normalize('NFD').replace(/[\u0300-\u036f]/g, '')
      .toUpperCase()
      .replace(/[^A-Z]+/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();
  }
  function provinciaDestino(t) {
    var e = S.snap && S.snap.est && S.snap.est[t.des];
    return e && e.prov ? e.prov : null;
  }
  function enZona(t, zona) {
    var lista = ZONAS[zona];
    if (!lista) return true;                        // «Toda España» incluye destinos sin provincia
    var prov = provinciaDestino(t);
    if (!prov) return false;
    var p = normalizar(prov);
    for (var i = 0; i < lista.length; i++) {
      var z = lista[i];
      if (p === z || p.indexOf(z + ' ') === 0 || p.slice(-(z.length + 1)) === ' ' + z) return true;
    }
    return false;
  }

  // BR-006: suma minutos a HH:mm con vuelta a 00:00 (INV-004)
  function addMin(hhmm, min) {
    var m = /^(\d{1,2}):(\d{2})/.exec(String(hhmm || ''));
    if (!m) return null;
    var tot = (parseInt(m[1], 10) * 60 + parseInt(m[2], 10) + Math.max(0, min || 0)) % 1440;
    if (tot < 0) tot += 1440;
    return pad(Math.floor(tot / 60)) + ':' + pad(tot % 60);
  }
  function llegadaEstimada(t) { return t.lleg ? addMin(t.lleg, num(t.ret) ? t.ret : 0) : null; }

  // OP-004 / BR-003 / INV-001
  function filasLlegadas() {
    var filas = S.trenes.filter(function (t) {
      return esActivo(t) && !sinRet(t) && num(t.ret) && t.ret >= 5 && enZona(t, S.zona);   // INV-010
    });
    // orden por retraso descendente, estable
    return filas.map(function (t, i) { return { t: t, i: i }; })
      .sort(function (a, b) { return (b.t.ret - a.t.ret) || (a.i - b.i); })
      .map(function (o) { return o.t; });
  }

  // BR-009 / INV-005 (independiente de la zona)
  function totales() {
    var act = S.trenes.filter(esActivo);
    var conDato = act.filter(function (t) { return !sinRet(t); });   // BR-024: fuera del total y del indicador
    var retrasos = conDato.filter(function (t) { return num(t.ret) && t.ret >= 5; }).length;
    var vals = conDato.map(function (t) { return Math.max(0, num(t.ret) ? t.ret : 0); })
      .sort(function (a, b) { return a - b; });
    var med = vals.length ? vals[Math.floor(vals.length / 2)] : (RODALIES ? null : 0);
    return { mapa: act.length, retrasos: retrasos, mediana: med };
  }

  /* ===================== Posición (BR-007, INV-002, POL-004) ===================== */

  function relojServidor() { return Date.now() + S.desfase; }

  function objetivo(t, ahoraServidor) {
    var x = t.x, y = t.y;
    if (S.reducido) return { x: x, y: y };                       // POL-004
    var vx = num(t.vx) ? t.vx : 0, vy = num(t.vy) ? t.vy : 0;
    if ((vx === 0 && vy === 0) || !num(t.ts)) return { x: x, y: y };
    var dt = (ahoraServidor - t.ts) / 1000;
    if (!(dt > 0)) dt = 0;                                       // INV-002
    if (dt > DT_MAX_S) dt = DT_MAX_S;
    return { x: x + vx * dt, y: y + vy * dt };
  }

  /* ===================== Cabecera (SK-001, BR-005, INV-003) ===================== */

  function hhmmDe(iso) {
    var ms = Date.parse(iso);
    if (!isFinite(ms)) return '--:--';
    var d = new Date(ms);
    return pad(d.getHours()) + ':' + pad(d.getMinutes());
  }

  function frescura() {
    var s = S.snap;
    if (!s) return S.falloConexion ? 'sinconexion' : 'cargando';
    var r = s.fuentes && s.fuentes.renfe;
    var hora = r && Date.parse(r.hora);
    var edad = isFinite(hora) ? (Date.now() - hora) / 1000 : Infinity;
    if (S.falloConexion || !r || r.ok === false || !(edad <= EDAD_MAX_S)) return 'antiguo';
    return 'vivo';
  }

  function pintarCabecera() {
    var c = tid('cabecera');
    var f = frescura();
    var txt;
    if (f === 'cargando') txt = 'Conectando…';
    else if (f === 'sinconexion') txt = 'Sin conexión. Aún no hay datos.';
    else if (f === 'antiguo') txt = txtCfg('textoAntiguo', 'Renfe no responde. Últimos datos de las ') + hhmmDe(S.snap.flotaHora);
    else txt = txtCfg('textoVivo', 'En vivo, datos de Renfe de las ') + hhmmDe(S.snap.flotaHora);   // BR-028
    var span = c.querySelector('.txt');
    if (span.textContent !== txt) span.textContent = txt;
    c.setAttribute('data-estado', f);
    tid('aviso-conexion').hidden = !S.falloConexion;
    if (RODALIES) pintarHorarioDia();
  }

  // BR-033 / BR-037 / FR-045 (solo modo Rodalies): día del horario cargado
  function pintarHorarioDia() {
    var h = tid('horario-dia');
    if (!h || !S.snap) return;
    var fecha = S.snap.horarioFecha;
    var txt = fecha ? 'Horario del ' + fecha : 'Horario del día no disponible';
    if (h.textContent !== txt) h.textContent = txt;
    h.setAttribute('data-horario', !fecha ? 'no-disponible' : (S.snap.horarioValido ? 'hoy' : 'otro-dia'));
    h.title = !fecha ? 'Sin horario oficial del día: los trenes sin retraso publicado quedan sin dato.'
      : (S.snap.horarioValido ? 'Horario oficial de Renfe del día: se usa para estimar el retraso cuando Renfe no lo publica.'
        : 'El horario cargado no es de hoy: no se usa para estimar retrasos.');
  }

  // BR-039 / FR-049 (solo modo Rodalies): recuento de trenes pintados con dato incoherente
  function pintarIncoherentes(n) {
    var e = tid('incoherentes');
    if (!e) return;
    var txt = n > 0 ? n + ' con dato incoherente' : '';
    if (e.textContent !== txt) e.textContent = txt;
    e.hidden = !(n > 0);
  }

  /* ===================== Red (OP-001, OP-002, BR-001, POL-005) ===================== */

  function cargarBase() {
    return fetch('/api/base', { cache: 'no-store' })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (b) { S.base = b; pintarBase(); })
      .catch(function () { /* OP-001: la interfaz continúa */ });
  }

  function redValida(seg) {
    return Array.isArray(seg) && seg.every(function (s) {
      return Array.isArray(s) && s.length === 4 && s.every(num);
    });
  }

  function cargarRed(version) {
    S.redPedida = version;
    return fetch('/api/red', { cache: 'no-store' })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (seg) {
        if (!redValida(seg)) throw new Error('red inválida');
        if (S.redPedida !== version) return;          // llegó tarde: hay otra versión en curso
        S.red = seg;                                  // reemplaza la geometría anterior
        pintarRed(version);
      })
      .catch(function () {
        // OP-002: se conserva la red anterior. Propuesta adoptada: permitir reintento
        // de la misma versión en la siguiente instantánea (ver DUDAS.md D-03).
        if (S.redVersion === version) S.redVersion = null;
      });
  }

  /* ===================== Estado (OP-003, BR-005) ===================== */

  function actualizar() {
    var mi = ++S.seq;
    return fetch('/api/estado', { cache: 'no-store' })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (s) {
        if (!s || !Array.isArray(s.trenes)) throw new Error('estado inválido');
        if (mi < S.seqAplicada) return;               // respuesta antigua fuera de orden
        S.seqAplicada = mi;
        aplicarInstantanea(s);
      })
      .catch(function () {
        if (mi < S.seqAplicada) return;
        // EVT-003: aviso y datos marcados como antiguos, sin sustituir los previos
        S.falloConexion = true;
        pintarCabecera();
        vigilar(null);                            // WF-004: la consulta fallida cuenta para BR-015
      });
  }

  function aplicarInstantanea(s) {               // EVT-001
    var g = Date.parse(s.generado);
    S.desfase = isFinite(g) ? g - Date.now() : 0;   // BR-007
    S.snap = s;
    S.trenes = s.trenes.filter(function (t) { return t && t.n != null; })
      .map(function (t) { var c = {}; for (var k in t) c[k] = t[k]; c.n = String(t.n); return c; });
    S.falloConexion = false;
    // POL-005 / EVT-002
    if (s.red != null && s.red !== S.redVersion) {
      S.redVersion = s.red;                     // se memoriza antes de confirmar (como el original)
      cargarRed(s.red);
    }
    if (S.sel && !trenSel()) S.sel = null;      // el tren seleccionado ya no está
    pintarTodo();
    vigilar(s);                                 // WF-004 / BR-011, después de pintar (INV-007)
  }

  /* ===================== Pintado del mapa (SK-003) ===================== */

  function pintarBase() {
    var g = $('#capa-base');
    g.textContent = '';
    var b = S.base;
    if (!b) return;
    var mar = sv('rect', { x: -2000, y: -2000, width: 5000, height: 5000, class: 'mar' });
    g.appendChild(mar);
    if (b.land) {
      ['prt', 'fra', 'and', 'mar', 'esp'].forEach(function (k) {
        if (typeof b.land[k] === 'string') g.appendChild(sv('path', { d: b.land[k], class: 'tierra tierra-' + k }));
      });
      Object.keys(b.land).forEach(function (k) {
        if (['prt', 'fra', 'and', 'mar', 'esp'].indexOf(k) === -1 && typeof b.land[k] === 'string')
          g.appendChild(sv('path', { d: b.land[k], class: 'tierra' }));
      });
    }
    (b.corr || []).forEach(function (pl) {
      if (!Array.isArray(pl)) return;
      var pts = pl.filter(function (p) { return Array.isArray(p) && num(p[0]) && num(p[1]); })
        .map(function (p) { return p[0] + ',' + p[1]; }).join(' ');
      if (pts) g.appendChild(sv('polyline', { points: pts, class: 'corr' }));
    });
    var lab = sv('g', { class: 'ciudades' });
    (b.principales || []).forEach(function (c) {
      if (!num(c.x) || !num(c.y)) return;
      lab.appendChild(sv('circle', { cx: c.x, cy: c.y, r: 3.5, class: 'ciudad' }));
      var t = sv('text', { x: c.x + 8, y: c.y - 8, class: 'ciudad-lbl' });
      t.textContent = c.n || '';
      lab.appendChild(t);
    });
    g.appendChild(lab);
    escalar();
  }

  function pintarRed(version) {
    var g = $('#capa-red');
    g.textContent = '';
    g.setAttribute('data-version', version == null ? '' : String(version));
    var col = CFG && Array.isArray(CFG.coloresRed) ? CFG.coloresRed : null;   // modo Rodalies: color de línea
    (S.red || []).forEach(function (s, i) {
      var l = sv('line', { x1: s[0], y1: s[1], x2: s[2], y2: s[3], class: 'via' });
      if (col && typeof col[i] === 'string' && /^#[0-9a-fA-F]{3,8}$/.test(col[i])) { l.setAttribute('class', 'via via-linea'); l.style.stroke = col[i]; }
      g.appendChild(l);
    });
  }

  function pintarEstaciones() {
    var g = $('#capa-estaciones');
    g.textContent = '';
    var est = (S.snap && S.snap.est) || {};
    Object.keys(est).forEach(function (cod) {
      var e = est[cod];
      if (!e || !num(e.x) || !num(e.y)) return;
      var gg = sv('g', { class: 'estacion' });
      gg.appendChild(sv('rect', { x: e.x - 2.5, y: e.y - 2.5, width: 5, height: 5, class: 'est-pt' }));
      var t = sv('text', { x: e.x + 7, y: e.y + 14, class: 'est-lbl' });
      t.textContent = e.n || cod;
      gg.appendChild(t);
      g.appendChild(gg);
    });
  }

  var marcadores = {};   // n → circle

  function pintarTrenes() {
    var g = $('#capa-trenes');
    var visibles = {};
    var ahora = relojServidor();
    var nIncoherentes = 0;
    S.trenes.forEach(function (t) {
      if (!esActivo(t) || !num(t.x) || !num(t.y)) return;   // BR-004: desconocidos fuera
      visibles[t.n] = true;
      var c = marcadores[t.n];
      if (!c) {
        c = sv('circle', { 'data-testid': 'marcador', 'data-tren': t.n, role: 'button', tabindex: '-1' });
        marcadores[t.n] = c;
        g.appendChild(c);
      }
      var nv = nivelTren(t);
      c.setAttribute('data-nivel', nv);
      if (RODALIES && t.lin) c.setAttribute('data-linea', String(t.lin));
      if (RODALIES && t.retEstimado && !sinRet(t)) c.setAttribute('data-ret-estimado', 'true');   // FR-045
      else c.removeAttribute('data-ret-estimado');
      if (incoherente(t)) { c.setAttribute('data-ret-incoherente', 'true'); nIncoherentes++; }   // BR-039
      else c.removeAttribute('data-ret-incoherente');
      c.setAttribute('class', 'tren ' + nv + (S.sel === t.n ? ' sel' : '') + (S.conAviso[t.n] ? ' con-aviso' : ''));
      if (S.conAviso[t.n]) c.setAttribute('data-aviso', 'abierto'); else c.removeAttribute('data-aviso');
      c.setAttribute('aria-label', (RODALIES && t.lin ? t.lin + ' · ' : '') + 'Tren ' + t.n + ', ' + durTren(t));
      posicionar(c, t, ahora);
    });
    Object.keys(marcadores).forEach(function (n) {
      if (!visibles[n]) { marcadores[n].remove(); delete marcadores[n]; }
    });
    // el seleccionado encima
    if (S.sel && marcadores[S.sel]) g.appendChild(marcadores[S.sel]);
    if (RODALIES) pintarIncoherentes(nIncoherentes);
    escalar();
  }

  function posicionar(c, t, ahora) {
    var p = objetivo(t, ahora);
    var x = r2(p.x), y = r2(p.y);
    if (c.getAttribute('data-x') !== String(x)) { c.setAttribute('data-x', x); c.setAttribute('cx', x); }
    if (c.getAttribute('data-y') !== String(y)) { c.setAttribute('data-y', y); c.setAttribute('cy', y); }
    return p;
  }

  function pintarRuta() {
    var g = $('#capa-ruta');
    g.textContent = '';
    var t = trenSel();
    if (!t) return;
    var est = (S.snap && S.snap.est) || {};
    var p = objetivo(t, relojServidor());
    var o = est[t.ori], d = est[t.des];
    var pts = [];
    if (o && num(o.x)) pts.push(o.x + ',' + o.y);
    pts.push(r2(p.x) + ',' + r2(p.y));
    if (d && num(d.x)) pts.push(d.x + ',' + d.y);
    if (pts.length > 1) g.appendChild(sv('polyline', { points: pts.join(' '), class: 'ruta' }));
    [[o, 'ruta-ori'], [d, 'ruta-des']].forEach(function (a) {
      if (a[0] && num(a[0].x)) g.appendChild(sv('circle', { cx: a[0].x, cy: a[0].y, r: 6, class: a[1] }));
    });
    var halo = sv('circle', { cx: r2(p.x), cy: r2(p.y), r: 14, class: 'halo', id: 'halo' });
    g.appendChild(halo);
  }

  // Escala visual: radios y textos constantes en píxeles a cualquier zoom
  function escalar() {
    var svg = tid('mapa');
    var w = svg.clientWidth || svg.getBoundingClientRect().width || 800;
    var h = svg.clientHeight || 600;
    var vb = S.vb || S.vbBase || VB_ESCRITORIO;
    var k = Math.max(vb.w / w, vb.h / h);          // unidades del plano por píxel (meet)
    svg.style.setProperty('--k', k);
    var rTren = (window.innerWidth <= BREAK_PX ? 7 : 6) * k;
    Object.keys(marcadores).forEach(function (n) {
      marcadores[n].setAttribute('r', r2(n === S.sel ? rTren * 1.5 : rTren));
    });
    var halo = document.getElementById('halo');
    if (halo) halo.setAttribute('r', r2(rTren * 2.8));
    svg.setAttribute('data-zoom', (S.vbBase ? S.vbBase.w / vb.w : 1).toFixed(2));
  }

  /* ===================== Vista / viewBox (BR-010) ===================== */

  function vistaBase() { return window.innerWidth <= BREAK_PX ? VB_MOVIL : VB_ESCRITORIO; }

  function aplicarVB(vb) {
    var b = S.vbBase;
    var w = Math.min(Math.max(vb.w, b.w / 64), b.w * 1.05);
    var cx = vb.x + vb.w / 2, cy = vb.y + vb.h / 2;
    var h = w * b.h / b.w;
    S.vb = { x: cx - w / 2, y: cy - h / 2, w: w, h: h };
    tid('mapa').setAttribute('viewBox', [S.vb.x, S.vb.y, S.vb.w, S.vb.h].map(r2).join(' '));
    escalar();
  }

  function restablecer() {
    S.vbBase = vistaBase();
    S.vb = null;
    aplicarVB({ x: S.vbBase.x, y: S.vbBase.y, w: S.vbBase.w, h: S.vbBase.h });
  }

  function zoom(factor, px, py) {      // factor > 1 acerca
    var vb = S.vb;
    if (px == null) { px = vb.x + vb.w / 2; py = vb.y + vb.h / 2; }
    var b = S.vbBase;
    var nw = Math.min(Math.max(vb.w / factor, b.w / 64), b.w * 1.05);
    var f = nw / vb.w;
    var nh = vb.h * f;
    var nx = px - (px - vb.x) * f, ny = py - (py - vb.y) * f;
    aplicarVB({ x: nx, y: ny, w: nw, h: nh });
  }

  function centrar(x, y) {
    var b = S.vbBase;
    var w = Math.min(S.vb.w, b.w / 3);
    var h = w * b.h / b.w;
    aplicarVB({ x: x - w / 2, y: y - h / 2, w: w, h: h });
  }

  function aPlano(clientX, clientY) {
    var svg = tid('mapa');
    var m = svg.getScreenCTM();
    if (!m) return null;
    var pt = svg.createSVGPoint();
    pt.x = clientX; pt.y = clientY;
    var r = pt.matrixTransform(m.inverse());
    return { x: r.x, y: r.y };
  }

  function instalarGestos() {
    var svg = tid('mapa');
    var punteros = {};
    var inicio = null;
    var movido = false;

    svg.addEventListener('wheel', function (ev) {
      ev.preventDefault();
      var p = aPlano(ev.clientX, ev.clientY);
      var f = Math.exp(-ev.deltaY * (ev.deltaMode === 1 ? 0.05 : 0.0015));
      zoom(f, p && p.x, p && p.y);
    }, { passive: false });

    svg.addEventListener('pointerdown', function (ev) {
      if (ev.button != null && ev.button !== 0 && ev.pointerType === 'mouse') return;
      punteros[ev.pointerId] = { x: ev.clientX, y: ev.clientY };
      movido = false;
      inicio = estadoGesto();
      svg.classList.add('arrastrando');
    });

    function estadoGesto() {
      var ids = Object.keys(punteros);
      if (!ids.length) return null;
      var a = punteros[ids[0]], b = punteros[ids[1]] || a;
      return {
        cx: (a.x + b.x) / 2, cy: (a.y + b.y) / 2,
        dist: Math.hypot(a.x - b.x, a.y - b.y),
        n: ids.length,
        vb: { x: S.vb.x, y: S.vb.y, w: S.vb.w, h: S.vb.h },
        ctm: svg.getScreenCTM()
      };
    }

    window.addEventListener('pointermove', function (ev) {
      if (!punteros[ev.pointerId]) return;
      punteros[ev.pointerId] = { x: ev.clientX, y: ev.clientY };
      var g = estadoGesto();
      if (!inicio || !g || g.n !== inicio.n) { inicio = g; return; }
      if (Math.hypot(g.cx - inicio.cx, g.cy - inicio.cy) > 4 || Math.abs(g.dist - inicio.dist) > 4) movido = true;
      if (!movido) return;
      var esc = inicio.ctm ? 1 / inicio.ctm.a : inicio.vb.w / (svg.clientWidth || 1);
      var vb = inicio.vb;
      var w = vb.w, h = vb.h, x = vb.x, y = vb.y;
      if (g.n >= 2 && inicio.dist > 0 && g.dist > 0) {       // pinza
        var f = inicio.dist / g.dist;
        var bb = S.vbBase;
        var nw = Math.min(Math.max(w * f, bb.w / 64), bb.w * 1.05);
        f = nw / w;
        // punto del plano bajo el centro inicial de la pinza
        var p0 = { x: x + w / 2, y: y + h / 2 };
        if (inicio.ctm) {
          var pt = svg.createSVGPoint(); pt.x = inicio.cx; pt.y = inicio.cy;
          var q = pt.matrixTransform(inicio.ctm.inverse()); p0 = { x: q.x, y: q.y };
        }
        x = p0.x - (p0.x - x) * f; y = p0.y - (p0.y - y) * f; w = nw; h = h * f; esc = esc * f;
      }
      x -= (g.cx - inicio.cx) * esc;
      y -= (g.cy - inicio.cy) * esc;
      aplicarVB({ x: x, y: y, w: w, h: h });
    });

    function fin(ev) {
      if (!punteros[ev.pointerId]) return;
      delete punteros[ev.pointerId];
      inicio = estadoGesto();
      if (!Object.keys(punteros).length) svg.classList.remove('arrastrando');
    }
    window.addEventListener('pointerup', fin);
    window.addEventListener('pointercancel', fin);

    svg.addEventListener('click', function (ev) {
      if (movido) { movido = false; return; }
      var m = ev.target.closest && ev.target.closest('[data-testid="marcador"]');
      if (m) seleccionar(m.getAttribute('data-tren'), false);
    });
  }

  /* ===================== Selección y ficha (BR-006, BR-010) ===================== */

  function trenSel() {
    if (!S.sel) return null;
    for (var i = 0; i < S.trenes.length; i++) {
      var t = S.trenes[i];
      if (t.n === S.sel && esActivo(t)) return t;
    }
    return null;
  }

  function seleccionar(n, centrarMapa) {       // EVT-005
    S.sel = n == null ? null : String(n);
    var t = trenSel();
    if (!t) S.sel = null;
    pintarTrenes();
    pintarRuta();
    pintarFicha();
    marcarFilas();
    if (t && centrarMapa) {
      var p = objetivo(t, relojServidor());
      centrar(p.x, p.y);
      if (window.innerWidth <= BREAK_PX) {
        var mw = document.querySelector('.mapa-wrap');
        if (mw && mw.scrollIntoView) mw.scrollIntoView({ block: 'start', behavior: S.reducido ? 'auto' : 'smooth' });
      }
    }
  }

  function nombreEst(cod) {
    var e = S.snap && S.snap.est && S.snap.est[cod];
    return e && e.n ? e.n : (cod != null ? String(cod) : '—');
  }

  function velocidadTxt(t) {                  // BR-006
    if (!num(t.kmh)) return 'calculando…';
    if (t.kmh < 4) return 'Parado';
    return Math.round(t.kmh) + ' km/h';
  }

  function pintarFicha() {
    var f = tid('ficha');
    var t = trenSel();
    if (!t) { f.hidden = true; return; }
    var tp = tipoDe(t);
    $('#ficha-tipo').textContent = NOMBRE_PROD[t.p] || (tp ? tp.nombre : '');
    $('#ficha-titulo').textContent = 'Tren ' + t.n;
    $('#ficha-ruta').textContent = nombreEst(t.ori) + ' → ' + nombreEst(t.des);
    var dl = $('#ficha-datos');
    dl.textContent = '';
    function fila(k, v, cls, testid) {
      var d = el('div', { class: 'fd' + (cls ? ' ' + cls : '') });
      d.appendChild(el('dt', null, k));
      var dd = el('dd', testid ? { 'data-testid': testid } : null, v);
      d.appendChild(dd);
      dl.appendChild(d);
      return dd;
    }
    if (RODALIES) { fichaRodalies(t, fila); f.hidden = false; return; }
    fila('Número', t.n);
    fila('Tipo', NOMBRE_PROD[t.p] || (tp ? tp.nombre : '—'));
    fila('Origen', nombreEst(t.ori));
    fila('Destino', nombreEst(t.des));
    fila('Retraso', durTxt(t.ret), 'ret-' + nivel(t.ret));
    if (t.ant != null || t.sig != null) fila('Tramo', nombreEst(t.ant) + ' → ' + nombreEst(t.sig));
    fila('Velocidad', velocidadTxt(t), null, 'ficha-velocidad');
    if (t.lleg) {
      fila('Llegada programada', t.lleg);
      fila('Llegada estimada', llegadaEstimada(t), 'ret-' + nivel(t.ret));
    }
    if (t.hs && t.ant !== t.sig) fila('Siguiente estación', nombreEst(t.sig) + ' · ' + t.hs);
    f.hidden = false;
  }

  // Ficha en modo Rodalies (BR-006 ampliada por BR-027; FR-011)
  function hhmmssLocal(ms) { var d = new Date(ms); return pad(d.getHours()) + ':' + pad(d.getMinutes()) + ':' + pad(d.getSeconds()); }
  function proximaTxt(t) {
    if (t.sig == null) return 'Sin dato';
    return nombreEst(t.sig) + (t.hs ? ' · ' + t.hs : '');
  }
  function fichaRodalies(t, fila) {
    $('#ficha-tipo').textContent = 'Rodalies';
    $('#ficha-titulo').textContent = 'Tren ' + t.n;
    $('#ficha-ruta').textContent = t.sig != null ? (t.ant === t.sig ? 'Detenido en ' : 'Hacia ') + nombreEst(t.sig) : 'Próxima estación sin dato';
    var lin = fila('Línea', t.lin || '—', 'fd-linea', 'ficha-linea');
    var col = CFG && CFG.coloresLinea && CFG.coloresLinea[t.lin];
    if (col && /^#[0-9a-fA-F]{3,8}$/.test(col)) lin.style.setProperty('--color-linea', col);
    fila('Número', t.n);
    fila('Retraso', durTren(t), 'ret-' + nivelTren(t));
    // BR-037 / FR-045 / INV-014: fuente del retraso; oculta y vacía si no hay dato
    var fuente = sinRet(t) ? '' : (t.retEstimado ? 'estimado con el horario oficial' : 'publicado por Renfe');
    var ff = fila('Fuente del retraso', fuente, 'fd-fuente', 'ficha-retraso-fuente');
    if (!fuente) ff.parentNode.hidden = true;
    fila(t.ant != null && t.ant === t.sig ? 'Estación actual' : 'Próxima estación', proximaTxt(t), 'fd-ancha', 'ficha-proxima');
    fila('Velocidad', velocidadTxt(t), null, 'ficha-velocidad');
    if (num(t.ts)) fila('Posición de las', hhmmssLocal(t.ts));
  }

  /* ===================== Lista y totales (SK-002) ===================== */

  function limiteFilas() { return window.innerWidth <= BREAK_PX ? 6 : 12; }   // BR-003

  function pintarLista() {
    var ol = $('#lista');
    ol.textContent = '';
    var filas = filasLlegadas();
    var lim = S.expandida ? filas.length : Math.min(filas.length, limiteFilas());
    var est = (S.snap && S.snap.est) || {};
    for (var i = 0; i < lim; i++) {
      var t = filas[i];
      var nv = nivel(t.ret);
      var tp = tipoDe(t);
      var li = el('li', { 'data-testid': 'fila-llegada', 'data-tren': t.n, tabindex: '0', 'data-nivel': nv,
        class: 'fila ' + nv + (S.sel === t.n ? ' sel' : ''), role: 'button',
        'aria-label': 'Tren ' + t.n + ' a ' + nombreEst(t.des) + ', ' + durTxt(t.ret) });
      var izq = el('div', { class: 'f-izq' });
      if (RODALIES) {                      // sin destino garantizado (BR-027): línea y próxima estación
        li.setAttribute('aria-label', (t.lin || 'Rodalies') + ' tren ' + t.n + ', ' + durTxt(t.ret));
        izq.appendChild(el('span', { class: 'f-dest' }, (t.lin ? t.lin + ' · ' : '') + (t.sig != null ? nombreEst(t.sig) : 'próxima estación sin dato')));
        izq.appendChild(el('span', { class: 'f-meta' }, 'Tren ' + t.n + (t.hs ? ' · llegada prevista ' + t.hs : '')));
        li.appendChild(izq);
        li.appendChild(el('span', { class: 'f-ret' }, '+' + t.ret + ' min'));
        ol.appendChild(li);
        continue;
      }
      izq.appendChild(el('span', { class: 'f-dest' }, nombreEst(t.des)));
      var meta = (NOMBRE_PROD[t.p] || (tp ? tp.nombre : '')) + ' ' + t.n;
      if (t.lleg) meta += ' · ' + t.lleg + ' → ' + llegadaEstimada(t);
      var d = est[t.des];
      if (d && d.prov) meta += ' · ' + d.prov;
      izq.appendChild(el('span', { class: 'f-meta' }, meta));
      li.appendChild(izq);
      li.appendChild(el('span', { class: 'f-ret' }, '+' + t.ret + ' min'));
      ol.appendChild(li);
    }
    // estado vacío (OP-004)
    var vacia = tid('lista-vacia');
    if (!filas.length) {
      vacia.textContent = S.trenes.length ? 'No hay trenes con 5 min o más de retraso para esta selección.'
        : 'Esperando datos de trenes…';
      vacia.hidden = false;
    } else vacia.hidden = true;
    var exp = tid('expandir');
    if (lim < filas.length) {
      exp.textContent = 'Ver las ' + filas.length + ' llegadas';
      exp.hidden = false;
    } else exp.hidden = true;

    var tt = totales();
    tid('total-mapa').textContent = String(tt.mapa);
    tid('total-retrasos').textContent = String(tt.retrasos);
    tid('mediana').textContent = tt.mediana === null ? '—' : String(tt.mediana);
    var sp = $('#sinpos');
    if (S.snap && num(S.snap.sinPosicion) && S.snap.sinPosicion > 0) {
      sp.textContent = S.snap.sinPosicion + (S.snap.sinPosicion === 1 ? ' tren sin posición disponible' : ' trenes sin posición disponible');
      sp.hidden = false;
    } else sp.hidden = true;
  }

  function marcarFilas() {
    Array.prototype.forEach.call(document.querySelectorAll('[data-testid="fila-llegada"]'), function (li) {
      li.classList.toggle('sel', li.getAttribute('data-tren') === S.sel);
    });
  }

  function pintarChips() {
    var c = $('#chips');
    c.textContent = '';
    TIPOS.forEach(function (t) {
      var b = el('button', { type: 'button', class: 'chip', 'data-testid': 'filtro-tipo', 'data-tipo': t.id });
      if (t.sinDatos) {
        b.disabled = true;
        b.setAttribute('aria-pressed', 'false');
        b.setAttribute('title', t.nombre + ': sin datos en esta aplicación');
        b.appendChild(el('span', null, t.nombre));
        b.appendChild(el('small', null, 'sin datos'));
      } else {
        b.setAttribute('aria-pressed', S.activos.indexOf(t.id) !== -1 ? 'true' : 'false');
        b.textContent = t.nombre;
        b.addEventListener('click', function () { alternarTipo(t.id); });
      }
      c.appendChild(b);
    });
  }

  function alternarTipo(id) {            // EVT-004
    var i = S.activos.indexOf(id);
    if (i === -1) S.activos.push(id); else S.activos.splice(i, 1);
    guardar('tipos', JSON.stringify(S.activos));
    S.expandida = false;
    Array.prototype.forEach.call(document.querySelectorAll('[data-testid="filtro-tipo"]'), function (b) {
      if (!b.disabled) b.setAttribute('aria-pressed', S.activos.indexOf(b.getAttribute('data-tipo')) !== -1 ? 'true' : 'false');
    });
    if (S.sel && !trenSel()) S.sel = null;
    pintarTodo();
  }

  function pintarTodo() {
    pintarEstaciones();
    pintarTrenes();
    pintarRuta();
    pintarLista();
    pintarFicha();
    pintarCabecera();
  }

  /* ===================== Animación (BR-007) ===================== */

  var rafId = null;
  function fotograma() {
    rafId = null;
    if (document.visibilityState === 'hidden') return;     // se detiene oculta
    var ahora = relojServidor();
    var tren = {};
    S.trenes.forEach(function (t) { tren[t.n] = t; });
    Object.keys(marcadores).forEach(function (n) {
      if (tren[n]) posicionar(marcadores[n], tren[n], ahora);
    });
    var halo = document.getElementById('halo');
    var ts = trenSel();
    if (halo && ts) {
      var p = objetivo(ts, ahora);
      halo.setAttribute('cx', r2(p.x)); halo.setAttribute('cy', r2(p.y));
    }
    rafId = requestAnimationFrame(fotograma);
  }
  function animar() { if (rafId == null && document.visibilityState !== 'hidden') rafId = requestAnimationFrame(fotograma); }

  /* ===================== Preferencias (BR-008) ===================== */

  function cargarPreferencias() {
    var t = leer('tipos');
    if (t != null) {
      try {
        var arr = JSON.parse(t);
        if (Array.isArray(arr)) S.activos = arr.filter(function (x) { return SOPORTADOS.indexOf(x) !== -1; });
      } catch (e) { /* valores por defecto */ }
    }
    var z = leer('zona');
    if (z && Object.prototype.hasOwnProperty.call(ZONAS, z)) S.zona = z;
  }

  function avisoInicial() {
    var aviso = tid('aviso-inicial');
    if (!aviso) return;                    // vistas publicadas: línea permanente, sin modal (BR-047)
    var omitir = leer('omitirAviso') === '1';
    var chk = tid('omitir-aviso');
    chk.checked = omitir;
    if (omitir) return;
    aviso.hidden = false;
    $('#velo').hidden = false;
    chk.addEventListener('change', function () { guardar('omitirAviso', chk.checked ? '1' : '0'); });
    tid('cerrar-aviso').addEventListener('click', function () {
      aviso.hidden = true;
      $('#velo').hidden = true;
    });
    setTimeout(function () { try { tid('cerrar-aviso').focus(); } catch (e) { /* */ } }, 0);
  }

  /* ===================== Vigilancia (fase 2: WF-004, SK-005, SK-006) ===================== */
  // La detección está en vigilante.js (funciones puras). Aquí solo se conecta con la vista.

  var CLAVE_REG = CLAVE + 'vigilancia';
  var V = window.Vigilante || null;
  var avisoEls = {};                       // id → <li data-testid="aviso">
  var falloGuardado = false;

  function nombreProducto(p) {
    var tp = TIPO_POR_PROD[p];
    return NOMBRE_PROD[p] || (tp ? tp.nombre : 'Tren');
  }

  function mensajeVig(txt, clase) {
    var m = $('#vig-msg');
    if (!m) return;
    m.textContent = txt || '';
    m.className = 'vig-msg' + (clase ? ' ' + clase : '');
    m.hidden = !txt;
  }

  function cargarRegistro() {
    var R = V.registroVacio();
    try {
      var raw = window.localStorage.getItem(CLAVE_REG);
      if (raw) R = JSON.parse(raw);
    } catch (e) {
      mensajeVig('No se pudo leer el registro guardado en este navegador; se empieza uno nuevo.', 'aviso');
    }
    return V.consistencia(R);             // INV-008: ningún estado revisado sin decisión registrada
  }

  function persistir() {                   // BR-019: fallos de almacenamiento tolerados con aviso
    try {
      window.localStorage.setItem(CLAVE_REG, JSON.stringify(S.vig.registro));
      if (falloGuardado) { falloGuardado = false; mensajeVig(''); }
    } catch (e) {
      falloGuardado = true;
      mensajeVig('No se pudo guardar el registro en este navegador. Se conserva mientras la página siga abierta; expórtalo para no perderlo.', 'aviso');
    }
  }

  // SK-005 sobre cada instantánea válida (o consulta fallida, s = null). Nunca toca S.trenes,
  // filtros ni lista (INV-007): solo lee la instantánea y sustituye el estado del vigilante.
  // BR-030: en modo Rodalies, umbrales de distancia en km convertidos al plano con `escalaKm`.
  function umbralesVig() {
    if (!(CFG && CFG.umbralesKm && num(CFG.escalaKm) && CFG.escalaKm > 0)) return undefined;
    var u = { escalaKm: CFG.escalaKm };
    if (num(CFG.umbralesKm.distEstacion)) u.distEstacion = CFG.umbralesKm.distEstacion * CFG.escalaKm;
    if (num(CFG.umbralesKm.velSalto)) u.velSalto = CFG.umbralesKm.velSalto * CFG.escalaKm;
    return u;
  }
  function distTxt(u) {
    var e = CFG && num(CFG.escalaKm) && CFG.escalaKm > 0 ? CFG.escalaKm : null;
    if (e && CFG.umbralesKm) return (u / e).toFixed(2).replace('.', ',') + ' km';
    return Math.round(u) + ' u';
  }
  function pintarUmbrales() {
    var U = V.UMBRALES;                      // POL-007
    var k = CFG && CFG.umbralesKm;
    var dist = k ? String(k.distEstacion).replace('.', ',') + ' km' : U.distEstacion + ' u';
    var salto = k ? String(k.velSalto).replace('.', ',') + ' km/s' : U.velSalto + ' u/s';
    $('#vig-umbrales').textContent = 'Umbrales: parado < ' + U.kmhParado + ' km/h durante ≥ ' + U.segParado + ' s a más de ' +
      dist + ' de una estación · salto > ' + salto + ' · posición congelada > ' + U.segCongelado +
      ' s · fuente sin datos frescos > ' + U.segFuente + ' s.';
  }

  function vigilar(s) {
    if (!V) return;
    try {
      var r = V.evaluar(S.vig.historial, S.vig.registro, s, relojServidor(),
        { ahoraNavegador: Date.now(), falloConsulta: !s, umbrales: umbralesVig() });
      S.vig.historial = r.historial;
      var c = r.cambios;
      var hubo = c.abiertos.length || c.actualizados.length || c.resueltos.length;
      S.vig.registro = r.registro;
      if (hubo) persistir();
      pintarAvisos();
    } catch (e) {
      mensajeVig('El vigilante no pudo evaluar la última instantánea; el resto de la aplicación sigue funcionando.', 'aviso');
    }
  }

  function marcarAvisosMapa() {            // EVT-006 / EVT-007
    var con = {};
    S.vig.registro.avisos.forEach(function (a) { if (a.estado === 'abierto' && a.tren) con[a.tren] = true; });
    S.conAviso = con;
    Object.keys(marcadores).forEach(function (n) {
      var m = marcadores[n];
      m.classList.toggle('con-aviso', !!con[n]);
      if (con[n]) m.setAttribute('data-aviso', 'abierto'); else m.removeAttribute('data-aviso');
    });
  }

  function textoEvidencia(a, e) {
    if (a.tipo === 'fuente') {
      if (e.consulta === 'fallida') return V.formato.hhmmss(Date.parse(e.hora)) + ' · consulta sin respuesta';
      return V.formato.hhmmss(Date.parse(e.hora)) + ' · fuente ' + (e.ok === false ? 'no operativa' : 'operativa') +
        ' · marca ' + (e.horaFuente ? V.formato.hhmm(Date.parse(e.horaFuente)) : 'ausente') +
        (e.edad != null ? ' · antigüedad ' + V.formato.duracion(e.edad) : '');
    }
    var partes = [V.formato.hhmmss(Date.parse(e.hora))];
    partes.push(e.kmh == null ? 'sin velocidad informada' : Math.round(e.kmh) + ' km/h');
    if (e.x != null && e.y != null) partes.push('x ' + Math.round(e.x) + ', y ' + Math.round(e.y));
    if (e.distEstacion != null) partes.push(distTxt(e.distEstacion) + ' de ' + e.estacion);
    return partes.join(' · ');
  }

  function crearAviso(a) {
    var li = el('li', { 'data-testid': 'aviso', 'data-id': a.id, tabindex: '0', class: 'av' });
    li.innerHTML =
      '<div class="av-cab"><span class="av-tipo"></span><span class="av-estado"></span></div>' +
      '<p class="av-tren"></p><p class="av-tiempos"></p>' +
      '<p class="av-exp" data-testid="explicacion"></p>' +
      '<ol class="av-evid" aria-label="Evidencias"></ol>' +
      '<ul class="av-dec"></ul>' +
      '<button type="button" class="av-corregir">Corregir decisión</button>' +
      '<div class="av-rev">' +
      '<input type="text" data-testid="nota" class="av-nota" maxlength="200" placeholder="Nota (opcional)" aria-label="Nota de la revisión">' +
      '<div class="av-botones"><button type="button" data-testid="confirmar" class="av-btn conf">Confirmar</button>' +
      '<button type="button" data-testid="descartar" class="av-btn desc">Descartar</button></div></div>';
    avisoEls[a.id] = li;
    return li;
  }

  function actualizarAviso(li, a, revs) {
    li.setAttribute('data-tipo', a.tipo);
    li.setAttribute('data-estado', a.estado);
    if (a.tren) li.setAttribute('data-tren', a.tren); else li.removeAttribute('data-tren');
    li.classList.toggle('sel', S.vig.sel === a.id);
    li.classList.toggle('con-tren', !!a.tren);
    li.querySelector('.av-tipo').textContent = V.NOMBRES[a.tipo];
    li.querySelector('.av-estado').textContent = V.ESTADOS[a.estado];
    var tren = a.tren ? nombreProducto(a.producto) + ' ' + a.tren +
      (a.origen || a.destino ? ' · ' + (a.origen || '—') + ' → ' + (a.destino || '—') : '') : 'Aviso global de la fuente de datos';
    li.querySelector('.av-tren').textContent = tren;
    li.querySelector('.av-tiempos').textContent = 'Primera detección ' + V.formato.hhmmss(Date.parse(a.primera)) +
      ' · última evidencia ' + V.formato.hhmmss(Date.parse(a.ultima)) +
      (a.resuelto ? ' · resuelto ' + V.formato.hhmmss(Date.parse(a.resuelto)) : '');
    li.querySelector('.av-exp').textContent = a.explicacion;
    var ol = li.querySelector('.av-evid');
    var firma = a.evidencias.length + '/' + a.nEvidencias + '/' + a.ultima;
    if (ol.getAttribute('data-firma') !== firma) {
      ol.setAttribute('data-firma', firma);
      ol.textContent = '';
      a.evidencias.forEach(function (e) { ol.appendChild(el('li', { 'data-testid': 'evidencia' }, textoEvidencia(a, e))); });
      if (a.nEvidencias > a.evidencias.length) ol.setAttribute('data-omitidas', String(a.nEvidencias - a.evidencias.length));
      ol.scrollTop = ol.scrollHeight;
    }
    var ul = li.querySelector('.av-dec');
    ul.textContent = '';
    revs.forEach(function (r) {
      var txt = (r.decision === 'confirmado' ? 'Confirmado' : 'Descartado') + ' por ' + r.operador + ' · ' +
        new Date(Date.parse(r.hora)).toLocaleString('es-ES') + (r.nota ? ' · «' + r.nota + '»' : '') +
        (r.corrige ? ' (corrección)' : '');
      ul.appendChild(el('li', { class: 'dec-' + r.decision }, txt));
    });
    var revisado = a.estado === 'confirmado' || a.estado === 'descartado';
    var corrigiendo = !!S.vig.correccion[a.id];
    li.querySelector('.av-corregir').hidden = !revisado || corrigiendo;
    li.querySelector('.av-rev').hidden = !(a.estado === 'abierto' || (revisado && corrigiendo));
  }

  function pintarAvisos() {
    if (!V) return;
    var lista = $('#vig-lista');
    var avisos = V.ordenar(S.vig.registro.avisos);          // POL-006
    var revsPor = {};
    S.vig.registro.revisiones.forEach(function (r) { (revsPor[r.aviso] = revsPor[r.aviso] || []).push(r); });
    var vivos = {};
    avisos.forEach(function (a, i) {
      vivos[a.id] = true;
      var li = avisoEls[a.id] || crearAviso(a);
      actualizarAviso(li, a, revsPor[a.id] || []);
      if (lista.children[i] !== li) lista.insertBefore(li, lista.children[i] || null);
    });
    Object.keys(avisoEls).forEach(function (id) {
      if (!vivos[id]) { avisoEls[id].remove(); delete avisoEls[id]; }
    });
    var abiertos = avisos.filter(function (a) { return a.estado === 'abierto'; }).length;
    tid('contador-avisos').textContent = String(abiertos);
    tid('panel-avisos').setAttribute('data-abiertos', String(abiertos));
    $('#vig-vacia').hidden = avisos.length > 0;
    marcarAvisosMapa();
  }

  function avisoDe(li) {
    var id = li && li.getAttribute('data-id');
    for (var i = 0; i < S.vig.registro.avisos.length; i++) if (S.vig.registro.avisos[i].id === id) return S.vig.registro.avisos[i];
    return null;
  }

  function seleccionarAviso(li) {           // BR-020 (no cambia filtros: INV-007)
    var a = avisoDe(li);
    if (!a) return;
    S.vig.sel = a.id;
    pintarAvisos();
    if (!a.tren) return;
    var t = null;
    S.trenes.forEach(function (x) { if (x.n === a.tren) t = x; });
    if (!t) { mensajeVig('El tren ' + a.tren + ' no aparece en la última instantánea.', 'info'); return; }
    if (!esActivo(t) || !num(t.x) || !num(t.y)) {
      mensajeVig('El tren ' + a.tren + ' no se muestra en el mapa con los filtros actuales; los filtros no se cambian.', 'info');
      return;
    }
    if (!falloGuardado) mensajeVig('');
    seleccionar(a.tren, true);
  }

  function revisar(li, decision) {          // SK-006 / BR-018
    var a = avisoDe(li);
    if (!a) return;
    var op = tid('operador').value;
    var nota = li.querySelector('.av-nota').value;
    var r = V.registrarRevision(S.vig.registro, a.id, decision, op, nota, Date.now());
    if (r.error) {
      mensajeVig(r.error, 'aviso');
      if (!String(op).trim()) tid('operador').focus();
      return;
    }
    S.vig.registro = r.registro;
    delete S.vig.correccion[a.id];
    li.querySelector('.av-nota').value = '';
    persistir();
    if (!falloGuardado) mensajeVig('Decisión registrada: ' + (decision === 'confirmado' ? 'confirmado' : 'descartado') + ' por ' + r.revision.operador + '.', 'info');
    pintarAvisos();                          // EVT-007
  }

  function exportarRegistro() {             // OP-005
    try {
      var datos = V.exportar(S.vig.registro, Date.now(), umbralesVig());
      var texto = JSON.stringify(datos, null, 2);
      var blob = new Blob([texto], { type: 'application/json' });
      var url = URL.createObjectURL(blob);
      var d = new Date();
      var a = el('a', { href: url, download: 'vialibre-avisos-' + d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()) +
        '-' + pad(d.getHours()) + pad(d.getMinutes()) + '.json' });
      a.hidden = true;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(function () { URL.revokeObjectURL(url); }, 5000);
      mensajeVig('Registro exportado: ' + datos.avisos.length + ' avisos y ' + datos.revisiones.length + ' revisiones.', 'info');
    } catch (e) {
      mensajeVig('No se pudo generar el fichero de exportación.', 'aviso');
    }
  }

  function iniciarVigilancia() {
    var panel = tid('panel-avisos');
    if (!V) {
      panel.querySelector('#vig-vacia').textContent = 'El vigilante no está disponible.';
      return;
    }
    S.vig.historial = V.historialVacio();
    S.vig.registro = cargarRegistro();
    pintarUmbrales();
    var op = tid('operador');
    op.value = leer('operador') || '';
    op.addEventListener('input', function () { guardar('operador', op.value); });
    $('#vig-lista').addEventListener('click', function (ev) {
      var li = ev.target.closest('[data-testid="aviso"]');
      if (!li) return;
      var b = ev.target.closest('button');
      if (b) {
        var tid2 = b.getAttribute('data-testid');
        if (tid2 === 'confirmar') revisar(li, 'confirmado');
        else if (tid2 === 'descartar') revisar(li, 'descartado');
        else if (b.classList.contains('av-corregir')) { S.vig.correccion[li.getAttribute('data-id')] = true; pintarAvisos(); }
        return;
      }
      if (ev.target.closest('input')) return;
      seleccionarAviso(li);
    });
    tid('exportar').addEventListener('click', exportarRegistro);
    pintarAvisos();
  }

  /* ===================== Teclado (BR-010) ===================== */

  function instalarTeclado() {
    document.addEventListener('keydown', function (ev) {
      var tg = ev.target;
      var tag = tg && tg.tagName;
      if (tg && tg.getAttribute && tg.getAttribute('data-testid') === 'aviso' && ev.key === 'Enter') {
        ev.preventDefault();
        seleccionarAviso(tg);                    // BR-020
        return;
      }
      if (tg && tg.closest && tg.closest('[data-testid="fila-llegada"]') && (ev.key === 'Enter')) {
        ev.preventDefault();
        seleccionar(tg.closest('[data-testid="fila-llegada"]').getAttribute('data-tren'), true);
        return;
      }
      if (tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA' || (tg && tg.isContentEditable)) return;
      if (ev.ctrlKey || ev.metaKey || ev.altKey) return;
      if (ev.key === 'Escape') {
        var inicial = tid('aviso-inicial');
        if (inicial && !inicial.hidden) { tid('cerrar-aviso').click(); return; }
        seleccionar(null);
      } else if (ev.key === '+' || ev.key === '=' || ev.key === 'Add') { zoom(1.5); }
      else if (ev.key === '-' || ev.key === '−' || ev.key === 'Subtract') { zoom(1 / 1.5); }
      else if (ev.key === '0') { restablecer(); }
    });
  }

  /* ===================== Arranque ===================== */

  function arrancar() {
    try {
      var mq = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)');
      if (mq) {
        S.reducido = !!mq.matches;
        var cambio = function () { S.reducido = !!mq.matches; pintarTrenes(); pintarRuta(); };
        if (mq.addEventListener) mq.addEventListener('change', cambio); else if (mq.addListener) mq.addListener(cambio);
      }
    } catch (e) { /* */ }

    cargarPreferencias();
    pintarChips();
    var sel = tid('zona');
    sel.value = S.zona;
    sel.addEventListener('change', function () {         // EVT-004; INV-005: no toca mapa ni totales
      S.zona = ZONAS.hasOwnProperty(sel.value) ? sel.value : 'todo';
      guardar('zona', S.zona);
      S.expandida = false;
      pintarLista();
    });

    restablecer();
    instalarGestos();
    instalarTeclado();

    $('#zoom-mas').addEventListener('click', function () { zoom(1.5); });
    $('#zoom-menos').addEventListener('click', function () { zoom(1 / 1.5); });
    $('#zoom-reset').addEventListener('click', restablecer);
    tid('cerrar-ficha').addEventListener('click', function () { seleccionar(null); });
    tid('expandir').addEventListener('click', function () { S.expandida = true; pintarLista(); });

    var lista = $('#lista');
    lista.addEventListener('click', function (ev) {
      var li = ev.target.closest('[data-testid="fila-llegada"]');
      if (li) seleccionar(li.getAttribute('data-tren'), true);
    });

    var anchoPrevio = window.innerWidth <= BREAK_PX;
    window.addEventListener('resize', function () {
      var movil = window.innerWidth <= BREAK_PX;
      if (movil !== anchoPrevio) { anchoPrevio = movil; restablecer(); pintarLista(); }
      else escalar();
    });

    avisoInicial();
    iniciarVigilancia();
    pintarTodo();

    // WF-001: base y estado al arrancar (OP-001 no bloquea OP-003)
    cargarBase();
    actualizar();

    // BR-005: turno cada 20 s solo con la pestaña visible
    setInterval(function () {
      if (document.visibilityState === 'visible') actualizar();
    }, INTERVALO_MS);
    // repintado de frescura (la edad avanza aunque no haya consulta)
    setInterval(pintarCabecera, 1000);

    document.addEventListener('visibilitychange', function () {
      if (document.visibilityState === 'visible') {
        actualizar();          // consulta inmediata al volver
        animar();
      }
    });
    animar();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', arrancar);
  else arrancar();
})();
