# Horario oficial y retraso estimado (capa 15)

**Alcance.** Retraso de Rodalies cuando Renfe no lo publica, calculado con el horario oficial del día. Paquete: `specs/010-retrasos-rodalies/`. Es una estimación informativa; no es oficial (constitución III).

## Glosario
| Término | Definición | Evitar |
|---|---|---|
| Horario del día | `horario-rodalies.json`: llegadas programadas por `trip_id` y `stop_id` para una `fecha` de servicio | Horario teórico genérico |
| Fecha de servicio | Día AAAAMMDD en Europe/Madrid al que pertenece el `service_id` del viaje | Fecha UTC |
| Retraso publicado | `tripUpdate.delay` del feed | — |
| Retraso estimado | Llegada prevista del feed menos llegada programada del horario del día | Retraso real |

## Reglas
- BR-032: Horario del día: `{fecha, generado, fuente, viajes: {trip_id: {stop_id: segundos desde la medianoche local}}}`, generado cada madrugada por `.github/workflows/horario.yml` y publicado en la rama `datos-horario`. La app lo lee de `VIALIBRE_CONFIG.horario` (por defecto `https://raw.githubusercontent.com/GuiMiran/vialibre-spectra/datos-horario/horario-rodalies.json`) y lo reutiliza durante 1 h.
- BR-033: Es válido si `fecha` coincide con la fecha de hoy en Europe/Madrid. Si no carga o no es válido: todos los trenes sin `delay` quedan con `retDesconocido` y la página muestra «Horario del día no disponible» (o «Horario del AAAA-MM-DD» si es de otro día).
- BR-034: Retraso estimado = redondeo(( `arrival.time` − (medianoche Europe/Madrid de `fecha` + programada[`tripId`][`stopId`]) ) / 60) para `stopTimeUpdate[0]`. Se marca `retEstimado: true`. Sin viaje o parada en el horario: `retDesconocido`.
- BR-035: `tripUpdate.delay`, si existe, manda sobre la estimación (BR-024).
- BR-036: Número de tren `n` = dígitos del `tripId` desde la posición 6 hasta la primera letra (`5151V77528R4` → `77528`); si no hay, la parte numérica de la etiqueta tras la línea.
- BR-037: La ficha indica «estimado con el horario oficial» o «publicado por Renfe»; la cabecera o el pie muestran el día del horario cargado.

## Invariantes
- INV-013: Ningún retraso estimado se calcula con un horario de otra fecha.
- INV-014: Si hay `delay` publicado, la ficha nunca dice «estimado».

## Criterios
`specs/010-retrasos-rodalies/spec.md`: AC-031..AC-036.

## Ampliación paquete 011 · coherencia
- BR-038: Un retraso estimado es incoherente si la llegada prevista supera en más de 120 min la última llegada programada del viaje en el horario del día.
- BR-039: Cualquier retraso, estimado o publicado, mayor de 240 min o menor de −30 min es incoherente. Un tren con retraso incoherente no lleva `ret`, lleva `retIncoherente: true`, se pinta en nivel `desconocido`, su ficha dice «dato incoherente del feed» y la página muestra «N con dato incoherente».
- INV-015: Ningún retraso incoherente aparece en la lista de llegadas, en el total de retrasos ni en el indicador central.
