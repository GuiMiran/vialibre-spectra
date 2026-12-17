/* Simulador de demostración de Vía libre (reconstrucción SPECTRA).
 * Genera respuestas sintéticas de /api/base, /api/red y /api/estado sobre geografía real
 * (Natural Earth, dominio público) y estaciones reales con trazado aproximado (líneas rectas
 * entre estaciones). Horarios, retrasos e incidencias son inventados y deterministas.
 * No usa ni imita datos de Renfe. */
(function (root) {
  'use strict';
  // [id, producto (p), estaciones, salidas cada N min, primera, última (h), velocidad media km/h, prefijo nº]
  var CORREDORES = [
    ['mad-svq', 2, ['MAD','CRE','PTL','COR','SVQ'], 30, 6, 21, 215, '02'],
    ['mad-agp', 2, ['MAD','CRE','PTL','COR','ANT','AGP'], 60, 6, 21, 210, '02'],
    ['mad-bcn', 2, ['MAD','GUA','CAL','ZAZ','LEI','TGC','BCN'], 30, 6, 21, 230, '03'],
    ['bcn-fig', 2, ['BCN','GRO','FIG'], 120, 7, 20, 180, '09'],
    ['mad-vlc', 28, ['MAD','CUE','VLC'], 60, 7, 21, 210, '06'],
    ['mad-alc', 2, ['MAD','CUE','ALB','ALC'], 90, 7, 20, 200, '05'],
    ['mad-mur', 11, ['MAD','CUE','ALB','MUR'], 180, 7, 19, 150, '04'],
    ['mad-ovi', 11, ['CHA','SEG','VLL','PAL','LEO','OVI','GIJ'], 120, 7, 19, 150, '04'],
    ['mad-lcg', 2, ['CHA','SEG','ZAM','OUR','SCQ','LCG'], 120, 7, 20, 190, '08'],
    ['mad-vgo', 11, ['CHA','SEG','ZAM','OUR','PON','VGO'], 240, 8, 18, 150, '08'],
    ['mad-bio', 11, ['CHA','SEG','VLL','BUR','VIT','BIO'], 180, 7, 19, 140, '04'],
    ['mad-sse', 11, ['CHA','VLL','BUR','VIT','SSE'], 240, 8, 18, 140, '04'],
    ['mad-sdr', 11, ['CHA','VLL','PAL','SDR'], 240, 8, 18, 130, '04'],
    ['bcn-vlc', 10, ['BCN','TGC','CAS','VLC','ALC'], 120, 7, 20, 120, '01'],
    ['bcn-bio', 11, ['BCN','LEI','ZAZ','LOG','VIT','BIO'], 360, 8, 16, 120, '00'],
    ['zaz-pna', 14, ['ZAZ','PNA'], 180, 7, 20, 100, '18'],
    ['mad-grx', 2, ['MAD','COR','ANT','GRX'], 180, 7, 19, 190, '02'],
    ['mad-tol', 3, ['MAD','TOL'], 30, 6, 22, 140, '08'],
    ['mad-sal', 3, ['CHA','AVI','SAL'], 120, 7, 21, 130, '08'],
    ['svq-cad', 14, ['SVQ','CAD'], 60, 6, 22, 90, '13'],
    ['svq-huv', 15, ['SVQ','HUV'], 120, 7, 21, 85, '13'],
    ['svq-alm', 16, ['SVQ','ANT','GRX','ALM'], 360, 7, 16, 95, '13'],
    ['mad-bjz', 18, ['MAD','CAC','MER','BJZ'], 240, 7, 18, 105, '17'],
    ['scq-vgo', 14, ['LCG','SCQ','PON','VGO'], 60, 6, 22, 110, '12'],
    ['zaz-hue', 14, ['ZAZ','HUE'], 180, 7, 20, 90, '18'],
    ['vlc-ter', 19, ['VLC','TER','ZAZ'], 360, 7, 15, 80, '18'],
    ['cor-jae', 15, ['COR','JAE'], 240, 7, 19, 90, '13']
  ];
  var PARADA_S = 120, DIA = 86400000, TZ = 'Europe/Madrid';

  function hash(s) { var h = 2166136261; for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
  function rnd(seed) { return (hash(String(seed)) % 10000) / 10000; }
  function km(a, b) {
    var R = 6371, t = Math.PI / 180, dLa = (b.lat - a.lat) * t, dLo = (b.lon - a.lon) * t;
    var h = Math.sin(dLa / 2) * Math.sin(dLa / 2) + Math.cos(a.lat * t) * Math.cos(b.lat * t) * Math.sin(dLo / 2) * Math.sin(dLo / 2);
    return 2 * R * Math.asin(Math.sqrt(h)) * 1.18; // factor de trazado
  }
  // Partes de fecha en hora peninsular
  var fmt = typeof Intl !== 'undefined' ? new Intl.DateTimeFormat('en-GB', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' }) : null;
  function partes(ms) { var o = {}; fmt.formatToParts(new Date(ms)).forEach(function (p) { o[p.type] = p.value; }); return o; }
  function medianocheLocal(ms) { var p = partes(ms); return ms - ((+p.hour * 3600 + +p.minute * 60 + +p.second) * 1000) - (ms % 1000); }
  function hhmm(ms) { var p = partes(ms); return p.hour + ':' + p.minute; }

  function crear(geo, opts) {
    var E = {}; Object.keys(geo.est).forEach(function (c) { var e = geo.est[c]; E[e.k] = { c: c, n: e.n, prov: e.prov, x: e.x, y: e.y, lat: e.lat, lon: e.lon }; });
    // Plantillas de recorrido: tiempos de llegada/salida acumulados por estación
    var plantillas = [];
    CORREDORES.forEach(function (c) {
      [c[2], c[2].slice().reverse()].forEach(function (seq, sentido) {
        var t = 0, paradas = [];
        seq.forEach(function (k, i) {
          if (i > 0) t += km(E[seq[i - 1]], E[k]) / c[6] * 3600;
          var llega = t; if (i > 0 && i < seq.length - 1) t += PARADA_S;
          paradas.push({ k: k, llega: llega, sale: t });
        });
        plantillas.push({ id: c[0] + ':' + sentido, p: c[1], paradas: paradas, cada: c[3], h0: c[4], h1: c[5], v: c[6], pref: c[7], dur: t, sentido: sentido });
      });
    });
    var red = [];
    CORREDORES.forEach(function (c) { for (var i = 1; i < c[2].length; i++) { var a = E[c[2][i - 1]], b = E[c[2][i]]; red.push([a.x, a.y, b.x, b.y]); } });

    // Posición de un servicio a "s" segundos desde su salida (sin retraso)
    function situar(pl, s) {
      var P = pl.paradas;
      if (s <= 0) return { x: E[P[0].k].x, y: E[P[0].k].y, ant: 0, sig: 1, mov: false };
      for (var i = 1; i < P.length; i++) {
        if (s < P[i].llega) {
          var a = E[P[i - 1].k], b = E[P[i].k], f = (s - P[i - 1].sale) / (P[i].llega - P[i - 1].sale);
          if (f < 0) return { x: a.x, y: a.y, ant: i - 1, sig: i, mov: false };
          return { x: a.x + (b.x - a.x) * f, y: a.y + (b.y - a.y) * f, ant: i - 1, sig: i, mov: true };
        }
        if (s < P[i].sale) return { x: E[P[i].k].x, y: E[P[i].k].y, ant: i, sig: Math.min(i + 1, P.length - 1), mov: false };
      }
      var u = P[P.length - 1]; return { x: E[u.k].x, y: E[u.k].y, ant: P.length - 2, sig: P.length - 1, mov: false };
    }

    function retrasoMin(num) {
      var r = rnd('ret' + num);
      if (r < 0.06) return -Math.ceil(rnd('adel' + num) * 3);
      if (r < 0.55) return Math.floor(rnd('a' + num) * 4);
      if (r < 0.82) return 5 + Math.floor(rnd('b' + num) * 10);
      return 15 + Math.floor(rnd('c' + num) * 45);
    }

    var K = (opts && opts.k) || 1, ANCLA = (opts && opts.ancla) || 0, VENT = 420000;
    var INI = medianocheLocal(ANCLA || Date.now()) + 8 * 3600000, SPAN = 13 * 3600000;
    // Reloj simulado: empieza a las 08:00 del día y recorre la jornada a K× en bucle
    function simAt(real) { return INI + (((real - ANCLA) * K) % SPAN + SPAN) % SPAN; }
    function pos2tren(pl, s) { return situar(pl, s); }
    function lejos(pi, pl) {
      var a = E[pl.paradas[pi.ant].k], b = E[pl.paradas[pi.sig].k];
      return Math.hypot(pi.x - a.x, pi.y - a.y) > 25 && Math.hypot(pi.x - b.x, pi.y - b.y) > 25;
    }
    function estado(real) {
      var ahora = simAt(real), dia0 = medianocheLocal(ahora), trenes = [], sinPos = 0;
      var vuelta = Math.floor(((real - ANCLA) * K) / SPAN);
      var ventana = Math.floor(real / VENT), iniVent = ventana * VENT, enVent = (real - iniVent) / 1000;
      var simIni = ahora - enVent * 1000 * K, servicios = [];
      plantillas.forEach(function (pl, ip) {
        for (var d = -1; d <= 0; d++) {
          var base = dia0 + d * DIA;
          for (var m = pl.h0 * 60; m <= pl.h1 * 60; m += pl.cada) {
            var num = pl.pref + String((ip * 97 + m + vuelta * 389 + (d + 1) * 211) % 1000).padStart(3, '0');
            var sv = { pl: pl, salida: base + m * 60000, num: num, ret: retrasoMin(num + base + vuelta) };
            sv.sIni = (simIni - sv.salida) / 1000 - Math.max(0, sv.ret) * 60;
            if (pl.p !== 3 && sv.sIni > 300 && sv.sIni < pl.dur - 900) { var pi = situar(pl, sv.sIni); if (pi.mov && lejos(pi, pl)) { sv.pi = pi; sv.h = hash(num + ':' + ventana); } }
            servicios.push(sv);
          }
        }
      });
      var cs = servicios.filter(function (x) { return x.pi; }).sort(function (a, b) { return a.h - b.h; });
      var detenido = cs[0] && cs[0].num, congelado = cs[1] && cs[1].num;
      servicios.forEach(function (sv) {
        var pl = sv.pl, num = sv.num, ret = sv.ret, salida = sv.salida, P = pl.paradas;
        var especial = num === detenido || num === congelado;
        var edadReal = 3 + Math.floor(rnd('obs' + num + Math.floor(real / 20000)) * 15);
        var s = (ahora - edadReal * 1000 * K - salida) / 1000 - Math.max(0, ret) * 60;
        if (!especial && (s < -60 || s > pl.dur + 120)) return;
        if (!especial && rnd('np' + num + Math.floor(real / 60000)) < 0.03) { sinPos++; return; }
        var pos = especial ? sv.pi : situar(pl, s), kmh = 0, vx = 0, vy = 0, ts = real - edadReal * 1000;
        if (!especial && pos.mov) {
          var p2 = situar(pl, s + 10);
          vx = (p2.x - pos.x) / 10 * K; vy = (p2.y - pos.y) / 10 * K;
          kmh = Math.round(pl.v * (0.85 + rnd('v' + num + Math.floor(real / 20000)) * 0.3));
        }
        if (num === detenido) { kmh = 0; ret = Math.max(0, ret) + Math.round(enVent / 60); }
        if (num === congelado) { ts = iniVent; kmh = Math.round(pl.v * 0.9); }
        var o = E[P[0].k], de = E[P[P.length - 1].k];
        var t = { n: num, p: pl.p, x: Math.round(pos.x * 10) / 10, y: Math.round(pos.y * 10) / 10, ret: ret, ts: ts,
          ori: o.c, des: de.c, ant: E[P[pos.ant].k].c, sig: E[P[pos.sig].k].c,
          lleg: hhmm(salida + P[P.length - 1].llega * 1000), kmh: kmh, acc: 0 };
        if (vx || vy) { t.vx = Math.round(vx * 1000) / 1000; t.vy = Math.round(vy * 1000) / 1000; }
        if (pos.sig !== pos.ant) t.hs = hhmm(salida + P[pos.sig].llega * 1000);
        trenes.push(t);
      });
      var est = {}; Object.keys(E).forEach(function (k) { var e = E[k]; est[e.c] = { n: e.n, prov: e.prov, x: e.x, y: e.y }; });
      var iso = new Date(real).toISOString(), obs = new Date(real - 6000).toISOString();
      return { trenes: trenes, est: est, fuentes: { renfe: { ok: true, hora: obs } }, red: 'sim-1', flotaHora: obs, generado: iso, sinPosicion: sinPos };
    }
    return {
      base: function () { return { land: geo.land, corr: [], principales: geo.principales }; },
      red: function () { return red; },
      estado: estado,
      horaSimulada: function (real) { return hhmm(simAt(real)); },
      k: K
    };
  }
  var api = { crear: crear };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.SimViaLibre = api;
})(this);
