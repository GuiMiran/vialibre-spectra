# Plan: 010-retrasos-rodalies

## Componentes
1. `ensayo/scripts/horario-rodalies.mjs` (Node, sin dependencias externas salvo `unzip` del sistema): recibe la ruta del zip GTFS y la fecha AAAAMMDD; lee `calendar.txt` para los `service_id` activos ese día, filtra `trips.txt` por rutas `51T*` y esos servicios, y extrae de `stop_times.txt` las llegadas. Salida compacta: `{fecha, generado, fuente, viajes: {trip_id: {stop_id: segundos}}}`.
2. `.github/workflows/horario.yml`: cada día a las 03:47 (Europe/Madrid, cron en UTC) y bajo demanda: descarga el zip, genera el fichero para el día y lo publica con un commit en la rama huérfana `datos-horario` (permiso `contents: write` solo en este workflow). En pull_request ejecuta solo un humo (genera y sube como artefacto, sin publicar).
3. `app/rodalies/adaptador.js`: carga el horario (caché 1 h), aplica FR-041..FR-044 y añade `retEstimado` y `horarioFecha` al estado.
4. `app/app.js` / `app/rodalies/pagina.js`: textos de FR-045 en ficha y cabecera, sin cambios en el modo base.

## Pruebas
Batería independiente `ensayo/evaluator5/` (caja negra; horario y GTFS-RT reservados servidos con page.route) y regresión con `evaluator3` y `evaluator4`. Prueba unitaria del script con un GTFS sintético mínimo.

## Agentes
Constructor (T005–T006) y evaluador (T007) con contexto separado. El orquestador hace el script y el workflow (T002–T004), que son infraestructura y cambio protegido.
