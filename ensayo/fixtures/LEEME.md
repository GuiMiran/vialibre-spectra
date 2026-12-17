Datos sintéticos para desarrollo. El plano del mapa es inventado (no es cartografía real).
- base.json → GET /api/base
- red-r1.json / red-r2.json → GET /api/red según la versión `red` del estado
- estado-vivo.json (r1, fresco), estado-r2.json (cambio de versión), estado-caida.json (fuentes.renfe.ok=false), estado-antiguo.json (400 s de antigüedad) → GET /api/estado
Las marcas temporales están fijadas al 2026-12-17T10:15:00Z: para ver "En vivo" hay que controlar el reloj o regenerarlas.
