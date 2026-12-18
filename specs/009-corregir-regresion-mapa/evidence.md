# Evidencia: 009-corregir-regresion-mapa

**Orden**: paquete en su propio commit; corrección y evidencia después. Los resultados válidos son los del CI de la PR #3.

## Diagnóstico
Batería `ensayo/evaluator3` sobre 47fb1ac: pasa=13, falla=10 (AC-005, AC-007, AC-009, AC-011, AC-012, AC-014, AC-015, AC-016, AC-019, AC-023). Causas en 54590c3: `proyectarSobreRed` en la extrapolación; panel de revisión y `aviso-limites` retirados del HTML; controles de revisión ocultos con `display: none` en `app/style.css`.

## Trazas
| Requisito | Tarea | Ficheros | Prueba | Evidencia | Resultado local |
|---|---|---|---|---|---|
| FR-036 | T002 | `app/app.js` (restaurado de 7d27f06) | AC-005, AC-007, AC-009, AC-019 | `ensayo/resultados-009/results-evaluator3.md` | pasa |
| FR-037 | T001 | `app/index.html`, `app/rodalies/index.html`, `app/style.css` | AC-012..AC-016 | ídem | pasa |
| FR-038 | T003 | `app/rodalies/pagina.js` y estilos de botones conservados | AC-028..AC-030 | `ensayo/resultados-009/results-evaluator4.md` | pasa |
| SC-006 | T004 | — | AC-001..AC-023 | evaluator3: 23/23 | pasa |
| SC-007 | T004 | — | AC-028..AC-030 | evaluator4: 3/3 | pasa |

## Límites
Se pierden los ajustes de `app/app.js` de 54590c3 que no rompían criterios (por ejemplo `dentroDeEspana`); se podrán recuperar dentro del paquete 007 con sus pruebas.

## Cambios protegidos
Ninguno.
