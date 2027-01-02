# Plan: URL canónica y vistas históricas

## Contexto técnico y constitución
HTML/CSS/JavaScript existentes, sin dependencias nuevas. BR-038 separa el artefacto de producción de la vista de ensayo; BR-047 conserva el modal de ensayo; INV-016 exige evidencia y revisión antes de promoción. El paquete se confirma antes de código; la aceptación corresponde a un evaluador independiente.

## Diseño y decisiones
`app/index.html` y `app/rodalies/index.html` reciben el mismo aviso visible con enlace directo, sin redirección. La fuente Rodalies se comparte con Vercel: `scripts/build-preview.mjs` retira el aviso del HTML generado, manteniendo las rutas y el resto de la vista. `app/style.css` comparte estilos adaptables para ambas vistas. README diferencia producción, referencia y previews.

## Validación y riesgos
Una prueba Node de constructor comprueba los avisos y que el build no los contenga; pruebas existentes y comprobación visual local de escritorio/móvil verifican navegación y controles. No confundir comprobaciones locales con aceptación independiente. El build compartido es el principal riesgo: comprobar explícitamente su salida. No hay cambios de datos, contratos ni modelos.

## Entrega
Registrar cambios en `app/TRAZA.md`, límites en `app/DUDAS.md` y evidencia en este paquete. Ejecutar el harness para el rango exacto de commits. Promoción, QA independiente y CI quedan para el propietario y evaluador.
