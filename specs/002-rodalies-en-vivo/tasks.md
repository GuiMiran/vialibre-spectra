# Tareas: 002-rodalies-en-vivo

## Fase A · Dominio y datos (antes del código)
- [x] T001 Añadir `.spectra/14-rodalies.md` y ampliar BR-002, BR-004, BR-006, OP-003 y la traza (FR-006..FR-014)
- [x] T002 Versionar `app/rodalies/data/rodalies-gtfs.json` y generar `base-cat.json` con `ensayo/scripts/rodalies-build.mjs` (FR-007, FR-013)
- [x] T003 Ampliar `ensayo/HARNESS.md` con los selectores de la ficha (línea, próxima estación) y el nivel `desconocido`
- [x] T004 Versionar `rele/worker.js` tal como está desplegado (FR-014)

## Fase B · Construcción (agente constructor)
- [x] T005 [P] Adaptador puro y su intercepción de fetch en `app/rodalies/adaptador.js` (FR-006, FR-008, FR-009, FR-010, FR-011, FR-014)
- [x] T006 Ganchos de configuración y nivel `desconocido` en `app/app.js`, `app/vigilante.js` sin cambiar el comportamiento base (FR-008, FR-012)
- [x] T007 Página `app/rodalies/index.html` con atribución y modo real (FR-013)

## Fase C · Evaluación (agente evaluador, en paralelo con B)
- [x] T008 [P] Batería `ensayo/evaluator3/` AC-017..AC-022 con casos reservados y mutantes (SC-006)
- [x] T009 Ejecutar regresión AC-001..AC-016 y AC-017..AC-023 en local y en CI (SC-004)

## Fase D · Publicación y evidencia
- [ ] T010 Publicar en GitHub Pages del propietario y comprobar datos reales con menos de 3 min (SC-005)
- [ ] T011 `evidence.md` con trazas, resultados de CI, límites y cambios protegidos
