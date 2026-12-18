# Especificación: corregir la regresión del commit 54590c3

**Paquete**: `009-corregir-regresion-mapa` · **Creado**: 2026-12-18 · **Estado**: Aprobado para implementación (corrección)

## Problema
El commit 54590c3 introdujo en `app/app.js`, `app/index.html` y `app/rodalies/index.html` cambios no cubiertos por ninguna spec aceptada que rompen 10 criterios en la batería independiente `ensayo/evaluator3` (CI de la PR #3 en rojo; local: pasa=13, falla=10):
- Proyección de los marcadores sobre la red (`proyectarSobreRed`): contradice BR-007 y POL-004 (AC-005, AC-007, AC-009, AC-019).
- Retirada del panel de revisión de la capa 13 (operador, evidencias, revisiones, umbrales, exportar) y del texto fijo `aviso-limites` (AC-012, AC-014, AC-015, AC-016; INV-008, INV-009; constitución III).

## Requisitos
- **FR-036**: Restaurar el comportamiento especificado de extrapolación (BR-007, POL-004): sin proyección sobre la red mientras BR-007 no se cambie mediante su paquete (007).
- **FR-037**: Restaurar el panel de vigilancia completo y el texto `aviso-limites` en la vista nacional y en Rodalies.
- **FR-038**: Conservar el selector de rutas del paquete 004 (AC-028..AC-030) y los demás cambios visuales que no alteran criterios.

## Criterios de éxito
- **SC-006**: `ensayo/evaluator3` vuelve a 23/23 (AC-001..AC-023) en CI.
- **SC-007**: `ensayo/evaluator4` sigue en 3/3 (AC-028..AC-030).

## Fuera de alcance
La proyección sobre la vía (US2 del paquete 007) se reintroducirá con su propio cambio de BR-007 y de los criterios afectados.
