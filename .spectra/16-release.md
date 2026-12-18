# 16 — Producto único y publicación verificable (Change 011)
## Reglas
- BR-038: el candidato Vercel expone / (AV/LD/MD Renfe) y /rodalies/ (Rodalies, capa 14/15). Las vistas de ensayo no forman parte del artefacto desplegable.
- BR-039: el proxy de Rodalies acepta GET a rutas fijas del relé y, si falla, Renfe directo. Nunca se reenvía una URL proporcionada por un cliente. El horario conserva las reglas BR-032–037.
- BR-040: datos ausentes no equivalen a retraso cero. Sin valores de retraso en Rodalies el indicador central es «—». La fecha de la cartografía/horario estático nacional se divulga y no se usan viajes de un horario de otro día para inferir rutas/productos.
- BR-041: version.json registra SHA de revisión real; si falta en Vercel se rechaza el build. Localmente, sin Git, se declara null.
### Aclaración BR-038 / BR-040 (solo nacional)
- La parada efectiva es la del vehículo, o en su ausencia la primera parada indicada en actualizaciones. Solo se usa una actualización de llegada correspondiente a esa parada. El retraso global de viaje, si viene publicado, prevalece; no se atribuyen horas ni retrasos de otra parada.
- Selección de cualquier tren visible con teclado Enter/Espacio, nombre accesible y foco visible; su ficha no depende de figurar en la lista de retrasos.
- La base cartográfica no válida o fallida no bloquea la flota; reintento en cada actualización si aún no hay base confirmada, sustitución atómica del grupo y sin duplicados.

## Invariantes
- INV-015: ninguna respuesta de producción se sustituye por fixtures; fuente no disponible implica 502 o dato desconocido conforme al contrato.
- INV-016: no se promueve el candidato sin evidencia del commit exacto y revisión humana; conservar producción anterior y evitar merges/despliegues automáticos.
## Trazabilidad
FR-046→BR-038, FR-047→BR-039, FR-048→BR-040/INV-015, FR-049→BR-041, FR-050→INV-016. AC-037/038/039 en specs/011-unificacion-vercel/spec.md.
