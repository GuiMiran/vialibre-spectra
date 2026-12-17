/* Rodalies en vivo · detalles de presentación de la página (no toca datos ni reglas). */
(function () {
  'use strict';
  // Leyenda de líneas con su color (base-cat.json, Renfe CC BY 4.0)
  var A = window.AdaptadorRodalies;
  if (A && A.cargarEstatico) {
    A.cargarEstatico().then(function (st) {
      var ul = document.getElementById('lineas-leyenda');
      if (!ul) return;
      var orden = Object.keys(st.lineas || {}).sort(function (a, b) {
        var pa = /^R\d/.test(a) ? 0 : 1, pb = /^R\d/.test(b) ? 0 : 1;
        if (pa !== pb) return pa - pb;
        return a.localeCompare(b, 'es', { numeric: true });
      });
      orden.forEach(function (l) {
        var li = document.createElement('li');
        li.textContent = l;
        var c = st.lineas[l].color;
        if (/^#[0-9a-fA-F]{3,8}$/.test(c || '')) li.style.setProperty('--color-linea', c);
        ul.appendChild(li);
      });
    }, function () { /* sin leyenda de líneas: la app sigue */ });
  }
  // Etiquetas de estación solo al acercar (205 estaciones en Cataluña)
  var svg = document.getElementById('mapa');
  if (svg && window.MutationObserver) {
    var ajustar = function () {
      var z = parseFloat(svg.getAttribute('data-zoom') || '1');
      svg.classList.toggle('cerca', z >= 2.4);
    };
    new MutationObserver(ajustar).observe(svg, { attributes: true, attributeFilter: ['data-zoom'] });
    ajustar();
  }
})();
