# Evidencia: 001-ensayo-fases-1-2

**Retrospectivo**: sí. Trabajo hecho el 2026-12-17 entre las 21:55 y las 22:45 CET, antes de adoptar Spec Kit (commit 4485e7d). Las ejecuciones locales están en `ensayo/resultados-fase1/` y `ensayo/resultados-fase2/`. Los resultados válidos para revisión son los del CI de este commit; los locales son orientativos.

## Historia divulgada
1. Revisión de las specs v0.1 (repositorio en ce0a5d3): se detectan 7 huecos que impedían una reconstrucción sin ambigüedad.
2. Specs v0.2: huecos cerrados a partir del comportamiento observable de la app de referencia en producción.
3. Fase 1: reconstructor (≈8 min, 1.381 líneas, 32 dudas) y evaluador (14 pruebas; mutante con 7 fallos en 6 criterios) en paralelo, contextos separados.
4. Fase 2: capa 13 escrita por el orquestador; reconstructor (≈12 min, ≈915 líneas, 25 dudas) y evaluador (5 pruebas; 3 mutantes detectados).
5. Demo simulada creada después de la evaluación; no forma parte de lo evaluado.

## Trazas
| Requisito | Invariantes / reglas | Tarea | Ficheros | Prueba | Evidencia | Resultado local |
|---|---|---|---|---|---|---|
| FR-001 | BR-003, BR-005, BR-007, BR-009, BR-010, POL-002 | T001 | `.spectra/03-business-rules.md`, `05`, `06`, `11` | AC-003, AC-006, AC-007, AC-010 | `ensayo/resultados-fase1/results.md` | pasa |
| FR-002 | INV-001..INV-005 | T002, T003 | `app/index.html`, `app/app.js`, `app/style.css`, `app/DUDAS.md`, `app/TRAZA.md` | AC-001..AC-010 | ídem | pasa |
| FR-003 | — | T004 | `ensayo/evaluator/` | AC-011 | ídem | pasa |
| FR-004 | BR-011..BR-020, INV-006..INV-009 | T006, T007 | `.spectra/13-vigilancia.md`, `app/vigilante.js`, `ensayo/evaluator2/` | AC-012..AC-016 + regresión | `ensayo/resultados-fase2/results.md` | pasa |
| FR-005 | Constitución III | T008 | `ensayo/demo/` | revisión manual | captura en la PR | revisado a mano |
| SC-001 | — | T005 | — | AC-001..AC-011 | resultados fase 1 | 11/11 |
| SC-002 | INV-007 | T007 | — | AC-001..AC-016 | resultados fase 2 | 16/16 |
| SC-003 | — | T004, T007 | — | mutantes | informes de los evaluadores | detectados |

## Límites conocidos
- Los tres agentes son el mismo modelo, separados solo por contexto.
- Las specs v0.2 se completaron mirando la app de referencia: el ensayo mide la calidad de las specs v0.2, no la de v0.1.
- El evaluador y el reconstructor compartían `ensayo/HARNESS.md` (selectores), que es parte del contrato de pruebas.
- Datos sintéticos en todas las pruebas.

## Cambios protegidos
Introducidos en 4485e7d por el orquestador, pendientes de revisión del propietario:
- `harness/check_change.py`
- `.github/workflows/sdd.yml`
- `AGENTS.md`
- `CLAUDE.md`
- `.specify/memory/constitution.md`
- `.specify/memory/.constitution-template.json` (generado por Spec Kit)

## Revisión
Pendiente: GuiMiran.
