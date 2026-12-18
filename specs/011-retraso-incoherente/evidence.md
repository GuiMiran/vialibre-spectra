# Evidencia: 011-retraso-incoherente

**Orden**: paquete en 068d331; capa 15 y arnés en 700c9e8; constructor en 4e2a93e; batería independiente, CI y evidencia después. Válidos: los resultados del CI de la PR.

## Trazas
| Requisito | Reglas | Tarea | Ficheros | Prueba (`ensayo/evaluator6`) | Evidencia | Resultado local |
|---|---|---|---|---|---|---|
| FR-046 · AC-037 | BR-038, INV-015 | T002 | `app/rodalies/adaptador.js` (`COHERENCIA`, `estimar`) | `test_ac037_*` (caso de producción y regla sola) | `ensayo/resultados-011/results.md` | pasa |
| AC-038 | BR-038 | T002 | ídem | `test_ac038_*` (+100 min coherente) | ídem | pasa |
| FR-047 · AC-039 | BR-039 | T002 | ídem (`fueraDeTope`) | `test_ac039_*` (estimado, publicado, adelanto y límites exactos) | ídem | pasa |
| FR-048 | BR-039, INV-015 | T002, T003 | `adaptador.js`, `app/app.js` | AC-037, AC-039 (fuera de lista, totales y mediana) | ídem | pasa |
| FR-049 · AC-040 | BR-039 | T003 | `app.js`, `app/rodalies/index.html`, `rodalies.css` | `test_ac040_contador[*]` | ídem | pasa |
| AC-041 | — | T004 | — | regresión de AC-001..AC-036 con evaluator5 (incluye evaluator3 y evaluator4) | ídem | pasa |
| SC-013 | — | T004 | `ensayo/evaluator6/` | 9 pruebas; 3 mutantes detectados | `ensayo/evaluator6/NOTAS.md` | 37 pasa · 0 falla · 4 sin evidencia (AC-024..AC-027) |
| SC-014 | — | T005 | producción | comprobación manual tras publicar | — | pendiente tras el merge |

Ejecución final del orquestador sobre 4e2a93e (el evaluador ejecutó antes mientras el constructor terminaba; se repitió para fijar la versión evaluada).

## Límites
- El hueco AC-024..AC-027 (paquete 003) sigue sin batería de caja negra; el CI lo excluye explícitamente.
- Un retraso publicado incoherente no se sustituye por la estimación: se descarta (BR-035 manda).
- Durante la regresión, alguna suite heredada intentó llegar al relé real y a `guimiran.github.io` (bloqueados por el proxy); ninguna prueba depende de ello.

## Cambios protegidos
- `.github/workflows/sdd.yml`: el job de aceptación ejecuta `ensayo/evaluator6` (AC-001..AC-041), con la misma exclusión explícita de AC-024..AC-027.

## Revisión
Pendiente: GuiMiran.
