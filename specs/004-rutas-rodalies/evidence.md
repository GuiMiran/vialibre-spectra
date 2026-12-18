# Evidencia: 004-rutas-rodalies

**Orden**: paquete en 93c7bc8; implementación en 54590c3; batería independiente y esta evidencia después. Los resultados válidos son los del CI de la PR #3.

## Trazas
| Requisito | Tarea | Ficheros | Prueba (caja negra, `ensayo/evaluator4`) | Evidencia | Resultado local |
|---|---|---|---|---|---|
| FR-018 · AC-028 | T001 | `app/rodalies/pagina.js`, `app/rodalies/rodalies.css` | `test_ac028_leyenda_botones` (18 botones, color de línea) | `ensayo/resultados-004/results.md` | pasa |
| FR-019 · AC-029 | T002, T003 | `app/rodalies/pagina.js`, `app/rodalies/index.html` (`#capa-ruta`) | `test_ac029_pulsar_r1` | ídem | pasa |
| FR-020 · AC-030 | T002 | `app/rodalies/pagina.js` | `test_ac030_repulsar_limpia`, `test_ac030_r2_sustituye`, `test_ac030_escape_limpia` | ídem | pasa |

US-014 queda cubierta por AC-028..AC-030 (5/5 pruebas). El evaluador no leyó `app/` y validó la batería con 6 mutantes, todos detectados (`ensayo/evaluator4/NOTAS.md`).

## Límites
- El commit 54590c3 mezcla este paquete con cambios del mapa nacional (`app/app.js`, `app/dev-server.js`, `app/index.html`, `app/style.css`, `ensayo/data-sources/`) que no cubre la spec 004; se divulgan en `specs/007-red-ferroviaria-completa/evidence.md`.
- Las etiquetas accesibles dicen «linea» sin tilde (no afecta a los criterios).
- Propuesta para el arnés: `data-testid="leyenda"` y `data-testid="linea"` con `data-linea`.

## Cambios protegidos
Ninguno en este paquete.
