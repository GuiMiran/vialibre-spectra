# Especificación: Retraso de Rodalies calculado con el horario oficial del día

**Paquete**: `010-retrasos-rodalies` · **Creado**: 2026-12-18 · **Estado**: Borrador para revisión
**Capas afectadas**: nueva `.spectra/15-horario.md`; amplía BR-024 (capa 14). El resto se conserva.

## Contexto (observado el 2026-12-18, 13:25–13:45 CET)
- El feed `trip_updates` de Renfe no trae ahora `delay` en ningún viaje (0 de 461), así que los 118 trenes de Rodalies salen como «sin dato de retraso».
- Cada viaje sí trae la hora prevista de llegada a su próxima parada (`stopTimeUpdate[0].arrival.time`, `stopId`).
- El `tripId` del tiempo real coincide exactamente con `trip_id` del GTFS estático de Renfe (`5151V25601R1`). En una muestra de 28 viajes, 28 tenían horario y el retraso calculado quedó entre 0 y 18 min.
- Renfe publica el GTFS por fechas (`service_id` de un solo día), así que un extracto fijo caduca: el horario hay que regenerarlo cada día.
- No había números de tren duplicados; el salto de 44 km del tren 25530 fue una anomalía puntual del feed (correctamente señalada por el vigilante).

## Historias
- **US-016 (Must)**: Como viajero quiero ver el retraso de cada tren de Rodalies aunque Renfe no lo publique, calculado con el horario oficial y explicado como estimación.
- **US-017 (Must)**: Como responsable quiero que el horario se actualice solo cada día y que, si falta o es de otro día, la app lo diga y no invente retrasos.

## Escenarios de aceptación
- **AC-031 · Retraso estimado**: Dado un viaje sin `delay` cuya llegada prevista a la parada P es 13:42 y cuyo horario oficial en P es 13:24, cuando se procesa, entonces el tren muestra +18 min en nivel grave, figura en llegadas con retraso y la ficha indica «estimado con el horario oficial».
- **AC-032 · Prioridad del dato publicado**: Dado un viaje con `delay` 300 s y horario que daría +18 min, entonces se muestra +5 min (manda el dato de Renfe) y la ficha no dice «estimado».
- **AC-033 · Sin horario**: Dado que el horario no se puede cargar, o su fecha no es la del día de servicio en Europe/Madrid, o el viaje o la parada no están en él, entonces el tren queda «sin dato de retraso» (nivel `desconocido`) y la página muestra «Horario del día no disponible» o el día al que corresponde.
- **AC-034 · Adelanto y redondeo**: Dada una llegada prevista 90 s antes de la programada, se muestra «1 min adelantado» (redondeo al minuto más cercano, BR-002).
- **AC-035 · Número de tren**: Dada la etiqueta `R4-77528-PLATF.(1)` con `tripId` `5151V77528R4`, la ficha y la lista muestran el número `77528`.
- **AC-036 · Regresión**: AC-001..AC-030 siguen pasando.

## Requisitos funcionales
- **FR-039**: Un proceso diario genera `horario-rodalies.json` a partir del GTFS «Horarios cercanías» de Renfe para la fecha de servicio en Europe/Madrid: por cada `trip_id` de Rodalies (rutas `51T*`) y cada `stop_id`, la hora programada de llegada en segundos desde la medianoche local; incluye `fecha` (AAAAMMDD), `generado` y `fuente`.
- **FR-040**: El fichero se publica en la rama `datos-horario` del repositorio y la app lo lee de `https://raw.githubusercontent.com/GuiMiran/vialibre-spectra/datos-horario/horario-rodalies.json` (URL configurable), con caché de una hora.
- **FR-041**: Si `delay` falta, `ret` = redondeo((`arrival.time` − (medianoche local de `fecha` + programada)) / 60); se marca `retEstimado`.
- **FR-042**: Si `delay` existe, manda sobre la estimación (BR-024 sin cambios).
- **FR-043**: Sin horario válido para el día, o sin viaje o parada en él, se mantiene `retDesconocido` (INV-011: no se inventan datos).
- **FR-044**: El número del tren sale de los dígitos del `tripId` tras el prefijo de servicio de 5 caracteres; si no hay, de la etiqueta.
- **FR-045**: La interfaz indica la fuente del retraso («estimado con el horario oficial» o «publicado por Renfe») y el día del horario cargado.

## Criterios de éxito
- **SC-010**: AC-031..AC-036 pasan en una evaluación independiente en CI.
- **SC-011**: El proceso diario genera el fichero con el GTFS real en CI (ejecución de humo) y su tamaño es menor de 1 MB.
- **SC-012**: En producción, con datos reales de un día laborable, más del 80 % de los trenes de Rodalies muestran retraso (publicado o estimado); comprobación manual registrada.

## Fuera de alcance
Otros núcleos de Cercanías (paquete 008), predicción de retrasos, llegadas a destino final.

## Supuestos
- El horario del día está en el GTFS publicado esa misma madrugada; si Renfe lo publica más tarde, la app muestra la falta de horario hasta la siguiente ejecución.
- La medianoche local se calcula para Europe/Madrid, incluidos los cambios de horario.
