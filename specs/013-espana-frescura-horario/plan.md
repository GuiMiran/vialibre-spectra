# Plan: 013-espana-frescura-horario
1. Capa 16: BR-042..BR-044 e INV-017, antes del código.
2. `deployment/live/lib/renfe.js`: corrección de la cabecera (FR-055) y productos (FR-058).
3. `ensayo/scripts/horario-nacional.mjs` y `.github/workflows/horario.yml`: generación diaria (FR-056).
4. `deployment/live/lib/horario.js` y `deployment/server.mjs`: lectura y validez (FR-057).
5. `deployment/live/public/app.js`: hora corregida y día del horario (AC-048, AC-050).
6. `landing/`: cifras y prueba (FR-059).

Riesgo: si Renfe congela el fichero pero sigue renovando `Last-Modified`, la edad podría encajar con el desfase durante unos minutos. Se acota con el margen de 180 s y se divulga la corrección. Si Renfe arregla su cabecera, la corrección deja de aplicarse sola.
Reversión: volver a promover en Vercel el despliegue anterior.
