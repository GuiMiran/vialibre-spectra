# Evidencia: 010-retrasos-rodalies

**Orden**: paquete Spec Kit en a774433; fase A (capa 15, generador, workflow, arnés) en 537fc02; constructor en 3d1617a; batería independiente, CI y esta evidencia después. Válidos: los resultados del CI de la PR.
**Base observada** (2026-12-18, 13:25–13:45 CET, con datos reales): 0 de 461 viajes con `delay` en el feed; 28 de 28 viajes de Rodalies con horario oficial y retraso calculado entre 0 y 18 min; sin números de tren duplicados.

## Trazas
| Requisito | Reglas | Tarea | Ficheros | Prueba | Evidencia | Resultado local |
|---|---|---|---|---|---|---|
| FR-039 | BR-032 | T002, T003 | `ensayo/scripts/horario-rodalies.mjs`, `test/horario-rodalies.test.mjs`, `.github/workflows/horario.yml` | prueba unitaria (2/2) y humo con el GTFS real en el CI de la PR | log del job «Generar horario del día» | 2/2 local; humo pendiente de CI |
| FR-040 | BR-032 | T003, T005 | `horario.yml` (rama `datos-horario`), `app/rodalies/adaptador.js` | AC-031 (URL interceptada) | `ensayo/resultados-010/results.md` | pasa |
| FR-041 · AC-031 | BR-034 | T005 | `adaptador.js` | `test_ac031_retraso_estimado` | ídem | pasa |
| FR-042 · AC-032 | BR-035, INV-014 | T005 | `adaptador.js`, `app/app.js` | `test_ac032_prioridad_delay` | ídem | pasa |
| FR-043 · AC-033 | BR-033, INV-013 | T005, T006 | `adaptador.js`, `app.js` | `test_ac033_*` (404, otra fecha, viaje o parada ausente) | ídem | pasa |
| AC-034 | BR-002, BR-034 | T005 | `adaptador.js` | `test_ac034_adelanto` | ídem | pasa |
| FR-044 · AC-035 | BR-036 | T005 | `adaptador.js` | `test_ac035_numero_tren` | ídem | pasa |
| FR-045 | BR-037 | T006 | `app.js`, `app/rodalies/index.html`, `rodalies.css` | AC-031, AC-032, AC-033 | ídem | pasa |
| AC-036 | — | T007 | — | evaluator3 (AC-001..AC-023) y evaluator4 (AC-028..AC-030) | `ensayo/resultados-010/results.md` | pasa |
| SC-010 | — | T007 | `ensayo/evaluator5/` | 7 pruebas, 6 mutantes detectados | `ensayo/evaluator5/NOTAS.md` | 32 pasa · 0 falla · 4 sin evidencia (AC-024..AC-027) |
| SC-011 | — | T003 | `horario.yml` | humo en PR (tamaño < 1 MB) | job del CI | pendiente de CI |
| SC-012 | — | T008 | producción | comprobación manual en un día laborable | — | pendiente del primer horario publicado tras el merge |

## Hueco conocido
AC-024..AC-027 (paquete 003: servidor de desarrollo, proxy local y CORS del relé) no tienen batería de caja negra; solo `test/local-connectivity.test.mjs` del propio paquete. Salen «sin evidencia» y el CI los excluye explícitamente y con comentario. Acción: batería propia en un paquete posterior.

## Dudas y límites (detalle en `app/DUDAS.md`, P10-01..P10-10)
- Tras la medianoche, los viajes del día de servicio anterior (horas > 24:00) quedan sin retraso: el fichero solo contiene la fecha de hoy.
- GTFS cuenta las horas desde «mediodía menos 12 h»; en los dos días de cambio de hora la estimación puede desviarse 1 h.
- Si el horario tarda más de 1 s, el primer pintado sale sin estimación y se corrige en el turno siguiente (20 s).
- Un 404 del horario deja un error de red en la consola del navegador, inevitable desde la página.
- La ficha muestra «18 min de retraso»; el «+18 min» aparece en la fila de llegadas.

## Cambios protegidos
- `.github/workflows/horario.yml` (nuevo): único workflow con `contents: write`, solo para publicar la rama `datos-horario`; en PR no publica.
- `.github/workflows/sdd.yml`: el job de aceptación ejecuta `ensayo/evaluator5` (AC-001..AC-036) y excluye de la comprobación solo AC-024..AC-027.

## Revisión
Pendiente: GuiMiran.
