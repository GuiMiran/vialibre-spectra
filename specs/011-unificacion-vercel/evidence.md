# Evidencia Change 011
**Estado**: PENDING — corrección de revisión, nuevo CI y evaluación independiente pendientes. Constructor local no independiente.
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


## Preview anterior (evidencia manual del constructor, no independiente)
- SHA observado: `c5e94b2ddfc129053068b3c01bfb8df6ed86084c`, [preview inmutable](https://via-libre-bru0jepbs-guidosof.vercel.app/), [despliegue](https://vercel.com/guidosof/via-libre/vUfvjQNdfz92XC4phgK1UeUM2tUG), Ready; version.json declara exactamente ese SHA. El 18/12/2026, 15:05–15:06 Europe/Madrid: nacional 139 posiciones publicadas, GPS fuente 14:05:56 (0 recientes), retrasos fuente 15:05:57, 67 ≥5 min; todos sin clasificar por horario nacional histórico. Rodalies: 125 posiciones, 40–41 ≥5 min, horario oficial 2026-12-18; R2 25432 presentó 35 min estimados con horario oficial y se comprobó su ficha y trazado R2. No se promovió el dominio de producción. Esta evidencia no cubre el SHA siguiente.
- CI candidato del SHA anterior: PASS. No se extrapola a la nueva revisión. QA independiente y promoción PENDING.

## T007 — revisión nacional, capa 16 (FR-046/048, AC-037/038)
- Parada efectiva y actualización correspondiente → `deployment/live/lib/renfe.js` → `deployment/live/test/renfe.test.js` (parada no coincidente y vehículo sin parada): PASS local.
- Base cartográfica reintentable y publicación atómica → `deployment/live/public/rules.js`, `app.js` de esa misma carpeta → `deployment/live/test/rules.test.js`: HTTP/error de formato, peticiones concurrentes, render fallido y recuperación sin duplicación: PASS local.
- Marcadores con rol de botón, foco, Enter/Espacio → `deployment/live/public/{app.js,index.html,style.css}`: revisión estática del constructor; smoke teclado del nuevo preview PENDING.
- `npm run test:release`: 26 pasan, 0 fallan en copia local del constructor; CI del nuevo SHA y prueba independiente PENDING. La copia local no sustituye al build Git del SHA final.
- La numeración concurrente de ambos paquetes 011 (P11-V04 en app/DUDAS.md) sigue pendiente de unificación de IDs; resolver antes de aprobar el merge definitivo. No se modifican las reglas de Rodalies ni el evaluador.
