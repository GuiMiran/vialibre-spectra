# Especificación: descartar retrasos estimados incoherentes

**Paquete**: `011-retraso-incoherente` · **Creado**: 2026-12-18 · **Estado**: Aprobado para implementación (corrección)
**Capas afectadas**: `.spectra/15-horario.md` (BR-038, BR-039, INV-015).

## Problema (observado en producción el 2026-12-18 a las 14:13 CET)
Con el paquete 010 en producción, 123 de 124 trenes tienen retraso, pero la lista muestra valores imposibles (+387 min, +265 min). Causa: algunos vehículos siguen enviando el `tripId` de un viaje ya terminado (por ejemplo `5151V28470R2`, programado de 06:52 a 08:11, con llegada prevista a las 14:13), y la resta con el horario da horas de retraso.

## Escenarios de aceptación
- **AC-037 · Viaje terminado**: Dado un viaje cuyo último horario programado es 08:11 y cuya llegada prevista es 14:13, cuando se procesa, entonces el tren queda en nivel `desconocido` con `data-ret-incoherente="true"`, la ficha dice «dato incoherente del feed», y no cuenta en la lista de llegadas, ni en el total de retrasos ni en el indicador central.
- **AC-038 · Retraso grande pero coherente**: Dado un viaje en curso (último horario 15:30) con llegada prevista 100 min después de la programada, entonces se muestra +100 min en nivel grave y aparece en llegadas.
- **AC-039 · Tope absoluto**: Dado un retraso estimado o publicado mayor de 240 min, o un adelanto mayor de 30 min, entonces se trata como en AC-037.
- **AC-040 · Contador visible**: Si hay trenes con dato incoherente, la página muestra cuántos («N con dato incoherente»).
- **AC-041 · Regresión**: AC-001..AC-036 siguen como en el paquete 010.

## Requisitos
- **FR-046**: Un retraso estimado es incoherente si la llegada prevista es posterior en más de 120 min a la última llegada programada del viaje.
- **FR-047**: Cualquier retraso (estimado o publicado) mayor de 240 min o menor de −30 min es incoherente.
- **FR-048**: Un tren con retraso incoherente no lleva `ret`; lleva `retIncoherente: true` y se trata como `retDesconocido` en lista, totales e indicador central (INV-010).
- **FR-049**: La ficha lo explica («dato incoherente del feed») y la página muestra el recuento.

## Criterios de éxito
- **SC-013**: AC-037..AC-041 pasan en una evaluación independiente en CI.
- **SC-014**: En producción, ningún tren de la lista supera los 240 min y la mediana no cambia más de 1 min respecto a la del paquete 010; comprobación manual registrada.
