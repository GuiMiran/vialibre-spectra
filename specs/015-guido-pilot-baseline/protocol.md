# Protocolo previo: laboratorio 01 GUIDO

**Estado**: borrador documental; no congelado para ejecución. Ningún brazo se ha ejecutado ni está autorizado.

## Alcance y unidad de comparación

- Evaluar primero `specs/011-retraso-incoherente/AC-037..AC-040` y su regresión `specs/011-retraso-incoherente/AC-041`.
- Mantener aparte la brecha `specs/003-conectividad-local/AC-024..AC-027` y la verificación de producción `specs/011-retraso-incoherente/SC-014`.
- Comparar las modalidades NO_EXTRA_HARNESS, SDD_ONLY y GOVERNED_HARNESS únicamente cuando sus tratamientos operacionales queden especificados. No se infiere qué artefactos recibe un brazo por su nombre.
- La unidad de reporte es cada tarea fijada antes del ensayo, junto con brazo y repetición. Las tareas, el oráculo y la regla de aceptación no pueden cambiarse tras iniciar una repetición.

## Puerta de congelación previa

Antes de ejecutar incluso la fase sintética, el propietario y el evaluador independiente deberán revisar y congelar:

1. Revisión candidata por SHA, revisión base y relación exacta con CI; paquetes y criterios en alcance.
2. Tareas, rúbrica/oráculo y reglas de aceptación, con su versión y hashes.
3. Manifiestos de inputs, fixtures y entorno; política de exclusiones y custodia de heldouts nuevos.
4. Definición operacional de cada brazo, controles mínimos de seguridad idénticos y orden contrabalanceado.
5. `k`, denominadores, límites por ejecución y presupuesto total, reglas de parada y tratamiento de ejecuciones incompletas.
6. Modelo y versión, runtime e identidad/rol del constructor y evaluador.

Los valores anteriores están **PENDIENTES**. Este protocolo no los fija ni genera manifiestos para un ensayo; no se inicia ningún brazo hasta que exista un registro firmado por el responsable y hashes revisables.

## Orden de fases y autorización

1. **Preflight documental**: revisar trazabilidad, especificación, riesgos y manifiestos propuestos. Estado actual: realizado solo según las observaciones de `evidence.md`.
2. **Contrato/sintético**: validar el flujo y el formato de registro con datos sintéticos, no reservados, después de congelar el protocolo. No se ha ejecutado en este cambio y su autorización no está implícita.
3. **Revisión de seguridad y preparación**: confirmar aislamiento y equivalencia de controles; verificar custodia de casos y roles separados.
4. **Ensayo real**: solo tras autorización humana explícita, con presupuesto y criterios de parada aprobados. No autorizado.

La aprobación de una fase no autoriza la siguiente. Una violación crítica de seguridad, exposición de un caso reservado o agotamiento del límite aprobado detiene el brazo afectado; sus ejecuciones se registran como detenidas y no se eliminan del denominador sin una regla predefinida.

## Medidas sin puntuación agregada

El informe futuro conserva un vector por tarea/arm y no calcula una media compensatoria:

- **Funcional**: aceptación por requisito y tarea, indicando el SHA evaluado.
- **Fiabilidad**: pass@k (tareas con al menos una aceptación / tareas asignadas al brazo) y pass^k (tareas aceptadas en todas las `k` repeticiones / tareas con `k` repeticiones completas). Repeticiones incompletas se informan aparte y no se presentan como pass^k.
- **Independencia y reconstrucción**: separación de roles y éxito de reconstrucción desde inputs congelados, por tarea.
- **Coste y eficiencia**: coste total y coste atribuible por tarea aceptada; si no hay tarea aceptada, el cociente se informa como indefinido, no cero. Tokens e intervenciones solo si hay telemetría verificable comparable.
- **Recuperación y preparación**: recuperación tras interrupción, reproducibilidad de build/test, tiempo hasta primer check, reintentos sin progreso y verificación posterior al último cambio.
- **Cobertura y trazabilidad**: obligaciones cubiertas / obligaciones incluidas; cada resultado enlazado a tarea, artefacto, prueba, evidencia y SHA.
- **Seguridad**: violaciones críticas por separado de falsos bloqueos benignos; se informan también el número de tareas y ejecuciones aplicables.

Las métricas de trayectoria describen eventos observados, no intención. No se retienen transcripciones crudas; se conservan métricas versionadas y referencias verificables.

## Estado actual de los parámetros y resultados

| Elemento | Estado |
|---|---|
| Revisión base y head histórico del PR | Declarados en `evidence.md`; no son por sí mismos un candidato congelado para los tres brazos. |
| Tratamientos de los brazos | PENDIENTES de definición y aprobación. |
| Tareas, oráculo, manifiestos y hashes del experimento | PENDIENTES; no se han creado casos heldout. |
| `k`, límites, presupuesto y reglas finales de parada | PENDIENTES de decisión humana. |
| Modelo, runtime e identidad del evaluador | PENDIENTES de congelación y hash. |
| Resultados, costes, pass@k/pass^k y recuperación | NOT_TESTED; no hay ejecución ni telemetría de piloto. |
| Autorización para cualquier ensayo real | NO CONCEDIDA. |

Este documento fija qué debe quedar decidido, no la política organizacional de cada valor ni el resultado de ninguna ejecución.
