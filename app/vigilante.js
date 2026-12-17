/* Vía libre — Vigilante de anomalías del feed (fase 2, spec 13-vigilancia.md).
 *
 * Módulo auditable y sin efectos: no toca el DOM, ni la red, ni el almacenamiento,
 * ni los datos de trenes que recibe (INV-007). Todas las funciones públicas son puras:
 * reciben copias o las hacen, y devuelven estructuras nuevas.
 *
 *   Vigilante.evaluar(historial, registro, instantanea, relojServidorMs, opciones)
 *     → { historial, registro, cambios: { abiertos, actualizados, resueltos } }      (SK-005)
 *   Vigilante.registrarRevision(registro, avisoId, decision, operador, nota, ahoraMs)
 *     → { registro, revision } | { registro, error }                                (SK-006)
 *   Vigilante.ordenar(avisos)          → copia ordenada según POL-006
 *   Vigilante.consistencia(registro)   → registro que cumple INV-008
 *   Vigilante.exportar(registro, ahoraMs) → objeto de OP-005
 *
 * Solo propone avisos (AG-003). La decisión es siempre humana (INV-008).
 */
(function (raiz) {
  'use strict';

  /* POL-007: todos los umbrales en una sola constante (se muestran en el panel). */
  var UMBRALES = Object.freeze({
    kmhParado: 4,          // BR-012 / BR-013: km/h por debajo de los cuales el tren cuenta como sin velocidad
    segParado: 300,        // BR-012: duración mínima de la racha (primer a último ts)
    tsDistintos: 3,        // BR-012: marcas ts distintas mínimas en la racha
    distEstacion: 15,      // BR-012 / glosario «Estación cercana»: unidades del plano
    velSalto: 3,           // BR-014: unidades del plano por segundo
    segCongelado: 300,     // BR-013: segundos de reloj del servidor con el mismo ts
    segFuente: 600,        // BR-015: segundos seguidos con la fuente caída o antigua
    edadFuente: 180,       // POL-003 / BR-005: antigüedad máxima de una fuente fresca
    historial: 30,         // BR-011: instantáneas por tren guardadas en memoria
    maxEvidencias: 100,    // límite de almacenamiento por aviso (se conserva siempre la primera)
    maxAvisos: 300         // límite del registro (se podan antes los «resueltos sin revisión»)
  });

  var NOMBRES = Object.freeze({
    parado: 'Parado fuera de estación',
    congelado: 'Posición congelada',
    salto: 'Salto incoherente',
    fuente: 'Fuente caída prolongada'
  });

  var ESTADOS = Object.freeze({
    abierto: 'Abierto', confirmado: 'Confirmado', descartado: 'Descartado', resuelto: 'Resuelto sin revisión'
  });

  /* ---------------- utilidades puras ---------------- */

  function num(v) { return typeof v === 'number' && isFinite(v); }
  function clonar(o) { return o == null ? o : JSON.parse(JSON.stringify(o)); }
  function iso(ms) { return num(ms) ? new Date(ms).toISOString() : null; }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function hhmmss(ms) {
    if (!num(ms)) return '--:--:--';
    var d = new Date(ms);
    return pad(d.getHours()) + ':' + pad(d.getMinutes()) + ':' + pad(d.getSeconds());
  }
  function hhmm(ms) {
    if (!num(ms)) return '--:--';
    var d = new Date(ms);
    return pad(d.getHours()) + ':' + pad(d.getMinutes());
  }
  function duracion(seg) {
    if (!num(seg) || seg < 0) seg = 0;
    if (seg < 90) return Math.round(seg) + ' s';
    return Math.round(seg / 60) + ' min';
  }
  function redondear(v, d) { var f = Math.pow(10, d || 0); return Math.round(v * f) / f; }
  function umbralesCon(extra) {
    var u = {};
    for (var k in UMBRALES) u[k] = UMBRALES[k];
    if (extra) for (var j in extra) if (num(extra[j])) u[j] = extra[j];
    return u;
  }

  function nombreEst(est, cod) {
    var e = est && cod != null ? est[cod] : null;
    return e && e.n ? String(e.n) : (cod != null ? String(cod) : null);
  }

  // Estación más cercana con coordenadas (BR-012). null si no hay estaciones con posición.
  function masCercana(est, x, y) {
    if (!est || !num(x) || !num(y)) return null;
    var mejor = null;
    Object.keys(est).forEach(function (cod) {
      var e = est[cod];
      if (!e || !num(e.x) || !num(e.y)) return;
      var d = Math.hypot(e.x - x, e.y - y);
      if (!mejor || d < mejor.d) mejor = { d: d, cod: cod, n: e.n ? String(e.n) : String(cod) };
    });
    return mejor;
  }

  /* ---------------- historial (BR-011) ---------------- */

  function historialVacio() { return { k: 0, trenes: {}, fuente: null }; }

  function observar(t, est, srv, k) {
    var c = masCercana(est, t.x, t.y);
    return {
      k: k,
      srv: srv,                                   // reloj del servidor al recibir (BR-007)
      ts: num(t.ts) ? t.ts : null,
      x: num(t.x) ? t.x : null,
      y: num(t.y) ? t.y : null,
      kmh: num(t.kmh) ? t.kmh : null,
      dist: c ? redondear(c.d, 1) : null,
      est: c ? c.n : null
    };
  }

  // Evidencia = valores observados + marca temporal (INV-006). No interpreta causas.
  function evidenciaTren(o) {
    return {
      hora: iso(num(o.ts) ? o.ts : o.srv),
      ts: o.ts,
      servidor: iso(o.srv),
      x: o.x, y: o.y, kmh: o.kmh,
      distEstacion: o.dist, estacion: o.est
    };
  }

  /* ---------------- registro de avisos ---------------- */

  function registroVacio() { return { avisos: [], revisiones: [] }; }

  function vigente(R, tipo, tren) {
    for (var i = 0; i < R.avisos.length; i++) {
      var a = R.avisos[i];
      if (a.vigente && a.tipo === tipo && a.tren === tren) return a;
    }
    return null;
  }

  function abrir(ctx, tipo, info, evidencias, detalle) {
    var srv = ctx.srv;
    var a = {
      id: 'av-' + srv + '-' + tipo + '-' + (info ? info.n : 'global'),
      tipo: tipo,
      tren: info ? info.n : null,
      producto: info ? info.p : null,
      ori: info ? info.ori : null,
      des: info ? info.des : null,
      origen: info ? info.origen : null,
      destino: info ? info.destino : null,
      estado: 'abierto',
      vigente: true,                 // la condición sigue observándose (deduplicación BR-016)
      primera: iso(srv),             // primera detección (reloj del servidor)
      ultima: iso(srv),              // última evidencia
      resuelto: null,
      nEvidencias: evidencias.length,
      evidencias: evidencias,
      detalle: detalle || {},
      explicacion: ''
    };
    // id único aunque coincidan marca y tipo
    var base = a.id, n = 1;
    while (ctx.R.avisos.some(function (x) { return x.id === a.id; })) a.id = base + '-' + (++n);
    a.explicacion = explicar(a, ctx.U);
    ctx.R.avisos.push(a);
    ctx.cambios.abiertos.push(a.id);                // EVT-006
    return a;
  }

  function anadir(ctx, a, evidencias, detalle) {
    evidencias.forEach(function (e) { a.evidencias.push(e); a.nEvidencias++; });
    while (a.evidencias.length > ctx.U.maxEvidencias) a.evidencias.splice(1, 1);   // se conserva la primera
    if (detalle) a.detalle = detalle;
    a.ultima = iso(ctx.srv);
    a.explicacion = explicar(a, ctx.U);
    if (ctx.cambios.actualizados.indexOf(a.id) === -1) ctx.cambios.actualizados.push(a.id);
  }

  // EVT-008: la condición desaparece. Solo un aviso abierto pasa a «resuelto»;
  // uno ya revisado conserva la decisión humana (INV-008) y deja de seguirse.
  function resolver(ctx, a) {
    a.vigente = false;
    if (a.estado === 'abierto') {
      a.estado = 'resuelto';
      a.resuelto = iso(ctx.srv);
      ctx.cambios.resueltos.push(a.id);
    }
  }

  /* ---------------- explicaciones (BR-017, INV-009) ---------------- */
  // Solo describen valores observados. Nunca atribuyen causas.

  // Fase 3 (BR-030): si los umbrales traen `escalaKm` (modo Rodalies), las distancias se explican en km.
  function km(U) { return num(U.escalaKm) && U.escalaKm > 0 ? U.escalaKm : null; }
  function dist(u, U) {
    var e = km(U);
    return e ? String(redondear(u / e, 2)).replace('.', ',') + ' km' : Math.round(u) + ' unidades';
  }

  function explicar(a, U) {
    var ev = a.evidencias, n = a.nEvidencias, ult = ev[ev.length - 1], pri = ev[0];
    if (a.tipo === 'parado') {
      var durP = (Date.parse(ult.hora) - Date.parse(pri.hora)) / 1000;
      return 'Sin velocidad (menos de ' + U.kmhParado + ' km/h) en ' + n + ' instantáneas durante ' + duracion(durP) +
        ', a ' + dist(ult.distEstacion, U) + ' de la estación más cercana (' + ult.estacion + ').';
    }
    if (a.tipo === 'congelado') {
      var durC = (Date.parse(ult.servidor) - Date.parse(pri.servidor)) / 1000;
      return 'La misma marca de posición (' + hhmmss(a.detalle.ts) + ') se repite en ' + n + ' instantáneas durante ' +
        duracion(durC) + ' de reloj del servidor, con ' + Math.round(ult.kmh) + ' km/h en la última.';
    }
    if (a.tipo === 'salto') {
      var d = a.detalle;
      var e = km(U);
      return 'Desplazamiento de ' + dist(d.distancia, U) + ' en ' + redondear(d.segundos, 1) +
        ' s entre dos observaciones consecutivas (' + (e ? String(redondear(d.velocidad / e, 2)).replace('.', ',') + ' km/s; umbral ' +
        String(redondear(U.velSalto / e, 2)).replace('.', ',') + ' km/s' : redondear(d.velocidad, 1) + ' unidades/s; umbral ' + U.velSalto) + ').' +
        (d.saltos > 1 ? ' Se han observado ' + d.saltos + ' desplazamientos así.' : '');
    }
    if (a.tipo === 'fuente') {
      var durF = (Date.parse(ult.hora) - Date.parse(a.detalle.desde)) / 1000;
      var fallos = ev.filter(function (e) { return e.consulta === 'fallida'; }).length;
      var ultMarca = null;
      for (var i = ev.length - 1; i >= 0; i--) if (ev[i].horaFuente) { ultMarca = Date.parse(ev[i].horaFuente); break; }
      return 'Sin datos frescos de la fuente durante ' + duracion(durF) + ' (' + n + ' comprobaciones' +
        (fallos ? ', ' + fallos + ' sin respuesta del servidor' : '') + '). Última marca de la fuente: ' +
        (num(ultMarca) ? hhmm(ultMarca) : 'no disponible') + '.';
    }
    return '';
  }

  /* ---------------- detectores (SK-005) ---------------- */

  // BR-012
  function paradoFuera(o, U) {
    return num(o.ts) && num(o.kmh) && o.kmh < U.kmhParado && num(o.dist) && o.dist > U.distEstacion;
  }

  function detectarParado(ctx, h, info) {
    var U = ctx.U, act = h[h.length - 1];
    var a = vigente(ctx.R, 'parado', info.n);
    var cond = paradoFuera(act, U);
    if (a) { if (cond) anadir(ctx, a, [evidenciaTren(act)]); else resolver(ctx, a); return; }
    if (!cond) return;
    var racha = [];
    for (var i = h.length - 1; i >= 0 && paradoFuera(h[i], U); i--) racha.unshift(h[i]);
    var distintos = {};
    racha.forEach(function (o) { distintos[o.ts] = true; });
    if (Object.keys(distintos).length < U.tsDistintos) return;
    if (racha[racha.length - 1].ts - racha[0].ts < U.segParado * 1000) return;
    abrir(ctx, 'parado', info, racha.map(evidenciaTren));
  }

  // BR-013
  function detectarCongelado(ctx, h, info) {
    var U = ctx.U, act = h[h.length - 1];
    var a = vigente(ctx.R, 'congelado', info.n);
    var mov = num(act.ts) && num(act.kmh) && act.kmh >= U.kmhParado;
    if (a) {
      if (mov && act.ts === a.detalle.ts) anadir(ctx, a, [evidenciaTren(act)]); else resolver(ctx, a);
      return;
    }
    if (!mov) return;
    var racha = [];
    for (var i = h.length - 1; i >= 0 && h[i].ts === act.ts; i--) racha.unshift(h[i]);
    if (act.srv - racha[0].srv > U.segCongelado * 1000) {
      abrir(ctx, 'congelado', info, racha.map(evidenciaTren), { ts: act.ts });
    }
  }

  // BR-014
  function detectarSalto(ctx, h, info) {
    var U = ctx.U, act = h[h.length - 1], prev = h[h.length - 2];
    var a = vigente(ctx.R, 'salto', info.n);
    if (a && a.estado !== 'abierto') { a.vigente = false; a = null; }
    if (!prev || !num(prev.ts) || !num(act.ts) || prev.ts === act.ts) return;
    if (!num(prev.x) || !num(prev.y) || !num(act.x) || !num(act.y)) return;
    var d = Math.hypot(act.x - prev.x, act.y - prev.y);
    var s = Math.abs(act.ts - prev.ts) / 1000;
    var v = d / s;
    if (!(v > U.velSalto)) return;            // un salto es un hecho puntual: no se resuelve solo
    var det = { distancia: d, segundos: s, velocidad: v, saltos: a ? (a.detalle.saltos || 1) + 1 : 1 };
    if (a) anadir(ctx, a, [evidenciaTren(prev), evidenciaTren(act)], det);
    else abrir(ctx, 'salto', info, [evidenciaTren(prev), evidenciaTren(act)], det);
  }

  // BR-015 (aviso global, sin tren)
  function detectarFuente(ctx, H, inst, ahoraNav, fallo) {
    var U = ctx.U, srv = ctx.srv, degradada, ev;
    if (fallo || !inst) {
      degradada = true;
      ev = { hora: iso(srv), consulta: 'fallida', ok: null, horaFuente: null, edad: null };
    } else {
      var r = inst.fuentes && inst.fuentes.renfe;
      var h = r ? Date.parse(r.hora) : NaN;
      var edad = isFinite(h) ? (ahoraNav - h) / 1000 : null;
      degradada = !r || r.ok === false || edad === null || edad > U.edadFuente;   // POL-003
      ev = { hora: iso(srv), consulta: 'respondida', ok: r ? r.ok !== false : null,
        horaFuente: r && r.hora ? String(r.hora) : null, edad: edad === null ? null : Math.round(edad) };
    }
    var a = vigente(ctx.R, 'fuente', null);
    if (!degradada) { H.fuente = null; if (a) resolver(ctx, a); return; }
    if (!H.fuente) H.fuente = { desde: srv, n: 0, obs: [] };
    H.fuente.n++;
    H.fuente.obs = H.fuente.obs.concat([ev]).slice(-U.historial);
    if (a) { anadir(ctx, a, [ev]); return; }
    if (srv - H.fuente.desde > U.segFuente * 1000) {
      var af = abrir(ctx, 'fuente', null, H.fuente.obs.slice(), { desde: iso(H.fuente.desde) });
      af.nEvidencias = H.fuente.n;                 // comprobaciones totales de la racha
      af.explicacion = explicar(af, U);
    }
  }

  /* ---------------- SK-005: evaluar una instantánea ---------------- */

  function evaluar(historial, registro, instantanea, relojServidorMs, opciones) {
    var op = opciones || {};
    var U = umbralesCon(op.umbrales);
    var H = clonar(historial) || historialVacio();
    var R = clonar(registro) || registroVacio();
    if (!H.trenes) H.trenes = {};
    var srv = num(relojServidorMs) ? relojServidorMs : Date.now();
    var ahoraNav = num(op.ahoraNavegador) ? op.ahoraNavegador : srv;
    var ctx = { U: U, R: R, srv: srv, cambios: { abiertos: [], actualizados: [], resueltos: [] } };
    var valida = instantanea && Array.isArray(instantanea.trenes);

    detectarFuente(ctx, H, valida ? instantanea : null, ahoraNav, !!op.falloConsulta || !valida);

    if (valida) {
      H.k = (H.k || 0) + 1;
      var est = instantanea.est || {};
      var vistos = {};
      instantanea.trenes.forEach(function (t) {
        if (!t || t.n == null) return;
        var n = String(t.n);
        if (vistos[n]) return;                     // número repetido: cuenta la primera aparición
        vistos[n] = true;
        var h = (H.trenes[n] || []).concat([observar(t, est, srv, H.k)]).slice(-U.historial);
        H.trenes[n] = h;
        var info = { n: n, p: num(t.p) ? t.p : null, ori: t.ori != null ? String(t.ori) : null,
          des: t.des != null ? String(t.des) : null, origen: nombreEst(est, t.ori), destino: nombreEst(est, t.des) };
        detectarParado(ctx, h, info);
        detectarCongelado(ctx, h, info);
        detectarSalto(ctx, h, info);
      });
      // trenes que llevan más de `historial` instantáneas sin aparecer salen de memoria
      Object.keys(H.trenes).forEach(function (n) {
        var h = H.trenes[n];
        if (!h.length || H.k - h[h.length - 1].k > U.historial) delete H.trenes[n];
      });
    }
    podar(R, U);
    return { historial: H, registro: R, cambios: ctx.cambios };
  }

  function podar(R, U) {
    while (R.avisos.length > U.maxAvisos) {
      var i = -1;
      for (var j = 0; j < R.avisos.length; j++) if (R.avisos[j].estado === 'resuelto') { i = j; break; }
      if (i === -1) break;                     // nunca se poda un aviso abierto o revisado
      R.avisos.splice(i, 1);
    }
  }

  /* ---------------- SK-006: registrar revisión (BR-018, INV-008) ---------------- */

  function registrarRevision(registro, avisoId, decision, operador, nota, ahoraMs) {
    var R = clonar(registro) || registroVacio();
    var a = null;
    for (var i = 0; i < R.avisos.length; i++) if (R.avisos[i].id === avisoId) a = R.avisos[i];
    var op = String(operador == null ? '' : operador).trim();
    if (!a) return { registro: R, error: 'No se encuentra el aviso.' };
    if (decision !== 'confirmado' && decision !== 'descartado') return { registro: R, error: 'Decisión no válida.' };
    if (!op) return { registro: R, error: 'Escribe tu nombre de operador para registrar la decisión.' };
    if (a.estado === 'resuelto') return { registro: R, error: 'El aviso ya se resolvió sin revisión; solo se revisan avisos abiertos.' };
    var previa = null;
    R.revisiones.forEach(function (r) { if (r.aviso === a.id) previa = r; });
    var rev = {
      id: 'rev-' + ahoraMs + '-' + (R.revisiones.length + 1),
      aviso: a.id,
      decision: decision,
      operador: op,
      nota: String(nota == null ? '' : nota).trim(),
      hora: iso(num(ahoraMs) ? ahoraMs : Date.now()),   // marca temporal del navegador
      corrige: previa ? previa.id : null,               // una corrección es una entrada nueva
      evidencia: clonar(a.evidencias),                  // evidencia vigente al decidir
      nEvidencias: a.nEvidencias,
      explicacion: a.explicacion
    };
    R.revisiones.push(rev);                             // entradas inmutables: solo se añaden
    a.estado = decision;
    if (a.tipo === 'salto') a.vigente = false;          // un salto nuevo abrirá otro aviso
    return { registro: R, revision: rev };
  }

  /* ---------------- INV-008: coherencia al cargar ---------------- */

  function consistencia(registro) {
    var R = clonar(registro) || registroVacio();
    if (!Array.isArray(R.avisos)) R.avisos = [];
    if (!Array.isArray(R.revisiones)) R.revisiones = [];
    R.avisos = R.avisos.filter(function (a) {
      return a && typeof a.id === 'string' && NOMBRES[a.tipo] && Array.isArray(a.evidencias) && a.evidencias.length > 0;  // INV-006
    });
    var ids = {};
    R.avisos.forEach(function (a) { ids[a.id] = true; });
    R.revisiones = R.revisiones.filter(function (r) {
      return r && ids[r.aviso] && (r.decision === 'confirmado' || r.decision === 'descartado') && r.operador && r.hora;
    });
    R.avisos.forEach(function (a) {
      var ult = null;
      R.revisiones.forEach(function (r) { if (r.aviso === a.id) ult = r; });
      if (ult) a.estado = ult.decision;
      else if (a.estado === 'confirmado' || a.estado === 'descartado' || !ESTADOS[a.estado]) a.estado = 'abierto';
      if (!num(a.nEvidencias)) a.nEvidencias = a.evidencias.length;
    });
    return R;
  }

  /* ---------------- POL-006 ---------------- */

  function ordenar(avisos) {
    return (avisos || []).map(function (a, i) { return { a: a, i: i }; }).sort(function (p, q) {
      var ap = p.a.estado === 'abierto' ? 0 : 1, aq = q.a.estado === 'abierto' ? 0 : 1;
      if (ap !== aq) return ap - aq;
      var tp = Date.parse(p.a.primera), tq = Date.parse(q.a.primera);
      if (tp !== tq) return tp - tq;
      return p.i - q.i;
    }).map(function (o) { return o.a; });
  }

  /* ---------------- OP-005 ---------------- */

  function exportar(registro, ahoraMs, umbrales) {
    var R = clonar(registro) || registroVacio();
    return {
      formato: 'vialibre-avisos/1',
      generado: iso(num(ahoraMs) ? ahoraMs : Date.now()),
      nota: 'Avisos del vigilante sobre datos públicos con retraso. No es un sistema de seguridad ferroviaria; las decisiones son humanas.',
      umbrales: umbralesCon(umbrales),
      avisos: ordenar(R.avisos).map(function (a) {
        return { id: a.id, tipo: a.tipo, tren: a.tren, estado: a.estado, primera: a.primera, ultima: a.ultima,
          resuelto: a.resuelto, origen: a.origen, destino: a.destino, explicacion: a.explicacion,
          nEvidencias: a.nEvidencias, evidencias: a.evidencias };
      }),
      revisiones: R.revisiones.map(function (r) {
        return { id: r.id, aviso: r.aviso, decision: r.decision, operador: r.operador, nota: r.nota, hora: r.hora,
          corrige: r.corrige, evidencia: r.evidencia };
      })
    };
  }

  var api = {
    UMBRALES: UMBRALES, NOMBRES: NOMBRES, ESTADOS: ESTADOS,
    historialVacio: historialVacio, registroVacio: registroVacio,
    evaluar: evaluar, registrarRevision: registrarRevision, consistencia: consistencia,
    ordenar: ordenar, exportar: exportar, explicar: explicar,
    formato: { hhmmss: hhmmss, hhmm: hhmm, duracion: duracion }
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else raiz.Vigilante = api;
})(typeof window !== 'undefined' ? window : this);
