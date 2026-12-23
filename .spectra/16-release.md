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

## Ampliación paquete 013 · vista España
- BR-042: si la cabecera de `vehicle_positions_LD` va por detrás de su `Last-Modified` HTTP justo la diferencia horaria vigente de Europe/Madrid (margen de −60 a 180 s), se le suma esa diferencia. Se conserva la hora original y la interfaz dice que está corregida. En cualquier otro caso se usa la hora publicada.
- BR-043: el horario nacional del día se genera cada madrugada desde el GTFS AV/LD/MD de Renfe Data (viajes de la fecha y de la víspera) y se publica en `datos-horario/horario-nacional.json.gz`. Vale si su fecha es la de hoy en Madrid, o la de ayer antes de las 06:00. Precisa BR-040: un viaje solo se asocia por `tripId` exacto.
- BR-044: sin horario válido, producto e itinerario quedan desconocidos; las posiciones se siguen mostrando.
- INV-017: ninguna hora corregida se presenta como publicada por Renfe.

FR-055→BR-042/INV-017, FR-056/FR-057→BR-043, FR-058→BR-044. AC-048..AC-052 en specs/013-espana-frescura-horario/spec.md.

## Ampliación paquete 014 · interfaz común
- BR-045: España y Rodalies comparten marca, selector de red, estado, mapa, leyenda, cifras, filtros, lista, ficha y atribución, en el mismo orden y con la misma hoja de estilos. Cada red solo añade lo propio: en España, itinerario, horas y zona; en Rodalies, líneas y vigilancia.
- BR-046: un nivel de retraso tiene el mismo color y texto en las dos redes. Un GPS antiguo se distingue además por la forma (contorno discontinuo), no solo por el color.
- BR-047: las vistas publicadas no abren un aviso modal. Muestran siempre una línea que dice que la aplicación no es oficial ni un sistema de seguridad. Precisa BR-008, que sigue vigente en la vista de ensayo.
- BR-048: los datos técnicos se consultan a demanda. Lo que cambia la lectura de lo mostrado (fuente antigua, hora corregida, horario ausente, avisos abiertos) se ve sin desplegar nada.
- INV-018: cambiar de red no cambia el significado de ningún color, cifra o control.

FR-060→BR-045/INV-018, FR-061→BR-045, FR-062→BR-047, FR-063→BR-045/BR-046/BR-048, FR-064→BR-045. AC-053..AC-059 en specs/014-interfaz-unificada/spec.md.
