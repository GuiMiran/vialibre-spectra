# Evidencia: 002-rodalies-en-vivo

**Herramientas**: GitHub Spec Kit 1.5.1 (`specify init`, `create-new-feature.sh`, `check-prerequisites.sh`, skill `speckit-analyze`). El paquete (spec, plan, tareas) se escribió y se confirmó en 7601614, antes de cualquier código. El análisis de consistencia dio 0 hallazgos críticos; sus 4 aclaraciones (A1, F1, U1, U2) se resolvieron en la capa 14 (34e35ef).
**Agentes**: constructor y evaluador en paralelo y con contexto separado (mismo modelo, Claude), cada uno con un paquete de contexto mínimo definido en plan.md. El evaluador no leyó `app/`.
**Resultados**: los locales son orientativos; los válidos son los del job «Pruebas de aceptación independientes» del CI para el commit final de la PR.

## Orden de commits
| Commit | Contenido |
|---|---|
| 7601614 | Paquete Spec Kit (solo spec.md, plan.md, tasks.md) |
| 34e35ef | Fase A: capa 14, datos estáticos, arnés y relé (T001–T004) |
| 92ccf54 | Fase B: adaptador, ganchos y página (T005–T007, constructor) |
| este commit | Fase C y D: batería `ensayo/evaluator3`, resultados locales, CI y evidencia (T008, T009, T011) |

## Trazas
| Requisito | Reglas / invariantes | Tarea | Ficheros | Prueba | Evidencia | Resultado local |
|---|---|---|---|---|---|---|
| FR-006 | BR-021 | T005 | `app/rodalies/adaptador.js` | `test_ac017_posiciones` | `ensayo/resultados-fase3/results.md` | pasa |
| FR-007 | BR-022, BR-027 | T002, T005 | `app/rodalies/data/*`, `ensayo/scripts/rodalies-build.mjs` | `test_ac017_posiciones`, `test_ac022_linea_y_proxima` | ídem | pasa |
| FR-008 | BR-024, INV-010 | T005, T006 | `adaptador.js`, `app/app.js` | `test_ac018_retrasos` | ídem | pasa |
| FR-009 | BR-025 | T005 | `adaptador.js` | `test_ac019_velocidad_estimada` | ídem | pasa |
| FR-010 | BR-026, BR-028 | T005, T006 | `adaptador.js`, `app.js` | `test_ac020_frescura[180/181]` | ídem | pasa |
| FR-011 | BR-027 | T005, T006 | `adaptador.js`, `app.js` | `test_ac022_linea_y_proxima` | ídem | pasa |
| FR-012 | BR-030 | T006 | `app.js`, `app/vigilante.js` | regresión AC-012..AC-016 (modo base) | ídem | pasa; umbrales en km sin prueba de aceptación propia: NOT_EVALUATED en modo Rodalies |
| FR-013 | BR-031, INV-012 | T002, T007 | `app/rodalies/index.html`, `data/LICENCIA.md` | `test_ac021_atribucion_y_modo` | ídem | pasa |
| FR-014 | BR-028, OP-006 | T004, T005 | `rele/worker.js`, `adaptador.js` | `test_ac020_caida_502` | ídem | pasa |
| SC-004 | AC-017..AC-023 | T008, T009 | `ensayo/evaluator3/` | 9 pruebas de fase 3 + regresión de 14 + 5 | ídem: 23/23 | pasa en local; CI pendiente |
| SC-005 | — | T010 | GitHub Pages | comprobación manual con datos reales | pendiente de publicación | pendiente |
| SC-006 | — | T008 | `ensayo/evaluator3/NOTAS.md` | 11 mutantes sobre un mock propio del evaluador | NOTAS.md | detectados 11/11 |

Criterios: AC-017, AC-018, AC-019, AC-020, AC-021, AC-022 y AC-023 pasan en `ensayo/resultados-fase3/results.md` (ejecución del orquestador, 2026-12-18 ~00:05 CET, commit de la rama anterior al push).

## Incidencias y límites
- El evaluador ajustó dos de sus pruebas tras la primera ejecución contra el candidato: una expresión regular («tren» en singular) y la zona horaria del navegador en AC-020, porque BR-028 no fija la zona de HH:MM. Las dos quedan anotadas en `ensayo/evaluator3/NOTAS.md`. Acción pendiente: precisar la zona en BR-028 en un cambio posterior.
- Hueco del arnés: no hay selector para el contador «sin posición» (propuesta: `data-testid="sin-posicion"`).
- Solo datos sintéticos con la forma real del feed; no se ha probado aún contra el relé desde `guimiran.github.io` (SC-005).
- El cruce `tripId` tiempo real ↔ GTFS estático no está verificado; por eso no se muestran destino ni llegada final.
- Dos vehículos con el mismo número se pisarían en el mapa (la app identifica por `n`).
- Primera ejecución local con `--out` relativo: los ficheros de evidencia acabaron en una subcarpeta y el resumen dio «sin evidencia»; se repitió con rutas absolutas (23/23) y el CI usa rutas absolutas.

## Cambios protegidos
- `.github/workflows/sdd.yml`: la prueba de aceptación ejecuta ahora la batería `ensayo/evaluator3` (AC-001..AC-023) con rutas absolutas.

- En la misma PR, introducidos en 4485e7d y divulgados en `specs/001-ensayo-fases-1-2/evidence.md`: `harness/check_change.py`, `AGENTS.md`, `CLAUDE.md`, `.specify/memory/constitution.md`, `.specify/memory/.constitution-template.json`.

## Revisión
Pendiente: GuiMiran.
