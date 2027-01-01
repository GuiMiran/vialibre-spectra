# Evidencia del constructor: URL canónica

Las comprobaciones locales son orientativas, no sustituyen a la evaluación independiente ni a CI sobre el SHA exacto. No se ha promovido ni desplegado.

| Requisito y criterio | Regla / tarea | Archivo y comprobación local |
|---|---|---|
| FR-065, AC-060 | T002 | `README.md`: URL pública diferenciada de referencia y evaluación; revisión del texto. |
| FR-066, AC-061, SC-019 | T003–T004 | `app/index.html`, `app/rodalies/index.html`, `app/style.css`; `node --test test/url-canonica.test.mjs`. Chromium local a 375 × 812 y 1366 × 768: enlace visible, altura 44 px tras cerrar el aviso inicial en la vista base y sin desbordamiento horizontal. |
| FR-067, AC-062 | BR-038, BR-047; T003–T005 | `scripts/build-preview.mjs`; prueba del build, mapa y navegación; las vistas históricas conservan mapa y controles. Rodalies → España navega a la vista histórica. No se cambian datos ni registros históricos. |
| FR-068, SC-020 | INV-016; T006–T008 | 49 pruebas de `npm run test:release` y 6 pruebas adicionales (`node --test test/url-canonica.test.mjs test/local-connectivity.test.mjs test/horario-rodalies.test.mjs`) pasan localmente. Harness y CI deben verificarse sobre commits exactos; aceptación independiente y promoción pendientes. |

El navegador bloqueó la navegación al dominio de producción (`ERR_BLOCKED_BY_CLIENT`): el destino del enlace es correcto pero su carga no se ha verificado aquí. Las fuentes externas de Rodalies también estaban bloqueadas o devolvieron 502. La prueba independiente, su mutante y la comprobación en una publicación autorizada quedan pendientes.

Harness local: `python3 -I harness/check_change.py 4a9b0f3db4307c76450d174a4422df9e5510ec4c 8829d66c1ef804b8a95d542580349bcc0ac4d4ad` → OK, dos commits. CodeQL no detectó lenguajes analizables; no realizó análisis.

## Cambios protegidos
Ninguno.
