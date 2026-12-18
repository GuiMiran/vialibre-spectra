/* Rodalies en vivo · detalles de presentación de la página (no toca datos ni reglas). */
(function () {
  'use strict';
  // Leyenda de líneas con su color (base-cat.json, Renfe CC BY 4.0)
  var A = window.AdaptadorRodalies;
  if (A && A.cargarEstatico) {
    A.cargarEstatico().then(function (st) {
      var ul = document.getElementById('lineas-leyenda');
      var capaRuta = document.getElementById('capa-ruta');
      if (!ul || !capaRuta) return;
      var activa = null;
      var ns = 'http://www.w3.org/2000/svg';

      function actualizarBotones() {
        Array.prototype.forEach.call(ul.querySelectorAll('button[data-linea]'), function (b) {
          var seleccionada = b.getAttribute('data-linea') === activa;
          b.setAttribute('aria-pressed', seleccionada ? 'true' : 'false');
          b.classList.toggle('activa', seleccionada);
        });
      }

      function mostrarRuta(linea) {
        capaRuta.textContent = '';
        activa = activa === linea ? null : linea;
        if (activa) {
          var datos = st.lineas && st.lineas[activa];
          var puntos = datos && Array.isArray(datos.puntos) ? datos.puntos : [];
          if (puntos.length > 1) {
            var ruta = document.createElementNS(ns, 'polyline');
            ruta.setAttribute('points', puntos.map(function (p) { return p[0] + ',' + p[1]; }).join(' '));
            ruta.setAttribute('class', 'ruta-linea-activa');
            ruta.setAttribute('data-linea', activa);
            ruta.setAttribute('aria-label', 'Recorrido de la linea ' + activa);
            var color = datos.color;
            if (/^#[0-9a-fA-F]{3,8}$/.test(color || '')) ruta.style.stroke = color;
            capaRuta.appendChild(ruta);
          }
        }
        actualizarBotones();
      }
      var orden = Object.keys(st.lineas || {}).sort(function (a, b) {
        var pa = /^R\d/.test(a) ? 0 : 1, pb = /^R\d/.test(b) ? 0 : 1;
        if (pa !== pb) return pa - pb;
        return a.localeCompare(b, 'es', { numeric: true });
      });
      orden.forEach(function (l) {
        var li = document.createElement('li');
        var boton = document.createElement('button');
        boton.type = 'button';
        boton.textContent = l;
        boton.setAttribute('data-linea', l);
        boton.setAttribute('aria-pressed', 'false');
        boton.setAttribute('aria-label', 'Mostrar recorrido de la linea ' + l);
        boton.addEventListener('click', function () { mostrarRuta(l); });
        li.appendChild(boton);
        var c = st.lineas[l].color;
        if (/^#[0-9a-fA-F]{3,8}$/.test(c || '')) li.style.setProperty('--color-linea', c);
        ul.appendChild(li);
      });
      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && activa) mostrarRuta(activa);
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
