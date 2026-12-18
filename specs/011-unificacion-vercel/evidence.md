# Evidencia Change 011
**Estado**: PENDING — pruebas del constructor ejecutadas localmente, no son evaluación independiente. CI y preview pendientes.
| Requisito | Regla | Tarea | Implementación | Evidencia |
|---|---|---|---|---|
| FR-046 / AC-037 | BR-038 | T002 | scripts/build-preview.mjs, deployment/live/public, app/rodalies | test/release-011.test.mjs build local y assets explícitos: PASS local |
| FR-047 / AC-038 | BR-039 | T003 | deployment/server.mjs, api | test/release-011.test.mjs rutas fijas y fallback: PASS local |
| FR-048 / AC-038 | BR-040 / INV-015 | T003 | deployment/server.mjs, app/app.js, deployment/live/public/app.js | pruebas nulos, fechas y errores: PASS local |
| FR-049 / AC-037 | BR-041 | T004 | build-preview.mjs, docs/deployment-011.md | prueba de SHA de entorno controlado: PASS local; SHA real en CI PENDING |
| FR-050 / AC-039 | INV-016 | T006 | docs/deployment-011.md, workflow | CI exacto, evaluación independiente, preview real PENDING |

Comando constructor: `npm run test:release`: 22 pasan, 0 fallan (fixtures solo en pruebas). `node --check deployment/live/public/app.js` y `node --check app/app.js`: OK. El smoke navegador local no pudo arrancar porque Chromium no está instalado de forma funcional en este entorno (sin evidencia visual). No se ha comprobado el feed live en el nuevo candidato Vercel. No afirmar SC-012 ni AC-039. 
Fuente recuperada: revisión Sites 446077300994a4e7f379d5089573da83eb72f6ff. El snapshot nacional del horario es de 2026-11-05; no infiere viajes de otro día. Los SHA Vercel previos son declaraciones de version.json, no fuente recuperada.
## Cambios protegidos
- .github/workflows/release-candidate.yml: nuevo job aislado de build y tests del constructor ligado al head SHA; no modifica ni sustituye INV-SDD-001 ni la batería independiente.
