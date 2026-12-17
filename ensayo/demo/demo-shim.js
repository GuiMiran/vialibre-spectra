/* Modo demostración: sirve /api/* desde el simulador local, sin servidor. */
(function () {
  'use strict';
  window.VIALIBRE_CONFIG = { textoVivo: 'Simulación en curso · datos de las ', textoAntiguo: 'Simulación sin datos frescos · últimos de las ' };
  var sim = window.SimViaLibre.crear(window.SIM_GEO, { k: 20, ancla: Date.now() });
  var fetchOriginal = window.fetch.bind(window);
  function json(obj) { return Promise.resolve(new Response(JSON.stringify(obj), { status: 200, headers: { 'Content-Type': 'application/json' } })); }
  window.fetch = function (url, opts) {
    var u = typeof url === 'string' ? url : (url && url.url) || '';
    var path = u.replace(/^https?:\/\/[^/]+/, '').split('?')[0];
    if (path === '/api/base') return json(sim.base());
    if (path === '/api/red') return json(sim.red());
    if (path === '/api/estado') return json(sim.estado(Date.now()));
    return fetchOriginal(url, opts);
  };
  function reloj() { var el = document.getElementById('demo-hora'); if (el) el.textContent = sim.horaSimulada(Date.now()); }
  setInterval(reloj, 1000);
  document.addEventListener('DOMContentLoaded', function () {
    reloj();
    var m = document.getElementById('demo-modal'), b = document.getElementById('demo-como');
    if (b && m && m.showModal) b.addEventListener('click', function () { m.showModal(); });
    try { if (m && m.showModal && !sessionStorage.getItem('demo-visto')) { sessionStorage.setItem('demo-visto', '1'); } } catch (e) {}
  });
})();
