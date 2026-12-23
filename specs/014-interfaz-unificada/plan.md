# Plan: 014-interfaz-unificada
1. Capa 16: BR-045..BR-048 e INV-018, antes del código.
2. `app/comun.css`: selector de red, línea de aviso, «Sobre los datos», atribución y nivel sin dato. Se publica en `/shared/` y la cargan las dos vistas (FR-060).
3. `app/rodalies/`: marca común, selector, sin modal, vigilancia plegada. `app/app.js` tolera páginas sin aviso inicial (FR-061, FR-062).
4. `deployment/live/public/`: misma estructura y clases que Rodalies; se conservan la lógica del mapa, las etiquetas y los datos (FR-063).
5. `scripts/build-preview.mjs`: rutas compartidas; el selector ya no se inyecta en el build.
6. Pruebas, regresión de caja negra, revisión con datos reales y landing (FR-064).

Riesgo: `app/style.css` y `app/app.js` los usa también la vista de ensayo. Se cubre con la regresión AC-001..AC-041.
Reversión: volver a promover en Vercel el despliegue anterior.
