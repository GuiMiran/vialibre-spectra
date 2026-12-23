# Especificación: frescura y horario del día en la vista España

**Paquete**: `013-espana-frescura-horario` · **Creado**: 2026-12-23 · **Estado**: Aprobado para implementación (corrección pedida por el propietario)
**Capas afectadas**: `.spectra/16-release.md` (BR-042..BR-044, INV-017).

## Problema (observado en producción el 2026-12-23 a las 12:18 CET)
1. Los 117 trenes salen como «antiguos». La cabecera de `vehicle_positions_LD.json` va una hora por detrás: su `Last-Modified` HTTP supera a `header.timestamp` en 3601 s, mientras que en `trip_updates_LD.json` y `vehicle_positions.json` la diferencia es de 0–1 s. Ningún vehículo trae `timestamp` propio.
2. Los 117 trenes salen «Sin clasificar». El horario empaquetado es del 2026-11-05 y BR-040 impide usarlo otro día. Con el GTFS de Renfe del 2026-12-23, los 166 `tripId` del feed tienen viaje.
3. La landing publica 7 baterías, 16 capas y 9 paquetes; en el repositorio hay 6, 17 y 10 antes de este cambio.

## Escenarios de aceptación
- **AC-048 · Desfase de la fuente**: Dada una cabecera de posiciones LD exactamente una diferencia horaria de Madrid (1 h en invierno, 2 h en verano) por detrás de `Last-Modified`, cuando se consulta el estado, entonces la hora se corrige, el tren cuenta como reciente y la página dice que la hora está corregida.
- **AC-049 · Sin corrección indebida**: Dada una cabecera antigua que no encaja con ese desfase, o una respuesta sin `Last-Modified`, entonces la hora publicada se conserva y el tren sigue como antiguo.
- **AC-050 · Horario del día**: Dado un horario nacional de la fecha de servicio, entonces los trenes con viaje muestran producto, origen y destino, y los filtros los cuentan.
- **AC-051 · Horario ausente o de otro día**: Dado un horario que falla o es de otra fecha, entonces los trenes se muestran «Sin clasificar», sin itinerario inventado y sin error.
- **AC-052 · Cifras de la landing**: Cada cifra contable de la landing coincide con el repositorio y una prueba lo comprueba.

## Requisitos
- **FR-055**: La corrección solo se aplica al feed de posiciones LD, solo por la diferencia horaria vigente de Europe/Madrid y con un margen de −60 a 180 s. La hora original se conserva en el estado.
- **FR-056**: Un generador crea cada madrugada el horario nacional desde el GTFS AV/LD/MD de Renfe Data con los viajes activos en la fecha y en la víspera, y lo publica en la rama `datos-horario`. Su fallo no impide publicar el de Rodalies.
- **FR-057**: El servidor lee ese horario de una URL fija, lo reutiliza hasta 1 h y solo lo usa si su fecha es la de hoy en Madrid, o la de ayer antes de las 06:00.
- **FR-058**: Los nombres de producto de Renfe se clasifican sin distinguir mayúsculas, incluidos «AVE Euromed» y «Regional».
- **FR-059**: `landing/cifras.json` y `landing/index.html` se actualizan y una prueba compara las cifras contables con el repositorio.

## Criterios de éxito
- **SC-017**: Con datos reales, al menos el 90 % de los trenes nacionales se clasifica y la fuente aparece como actualizada; comprobación manual registrada.

## Fuera de alcance
Retrasos nacionales estimados, incidencias, otros operadores, despliegue en producción y evaluación independiente (la hace un evaluador distinto del constructor).
