# Evidencia: 007-red-ferroviaria-completa

**Estado**: solo planificación (1092f07). Ninguna tarea T001..T023 está hecha ni evaluada en esta PR.

## Divulgación
El commit 54590c3 («improve map and Rodalies route navigation»), posterior al paquete, cambia el mapa nacional sin que haya tareas marcadas ni pruebas de este paquete:
- `app/dev-server.js`: red de 27 corredores escrita a mano sobre la geografía de la demo simulada (`ensayo/demo/sim-geo.js`) y ajuste de estaciones al mapa. No es la red del GTFS de Renfe que pide FR-028.
- `app/app.js`, `app/index.html`, `app/style.css`: ajustes visuales del mapa.
- `ensayo/data-sources/renfe-avld-gtfs.json`: manifiesto de la fuente (T002 parcial, sin verificar la descarga).
La regresión AC-001..AC-023 de la batería `ensayo/evaluator3` se ejecuta en el CI de la PR #3 sobre ese estado.

## Requisitos
| Requisito | Estado |
|---|---|
| FR-028, FR-029, FR-030, FR-031, FR-032, FR-033, FR-034, FR-035 | NOT_EVALUATED: sin implementar |
| SC-001, SC-002, SC-003, SC-004, SC-005 | NOT_EVALUATED |

## Cambios protegidos
Ninguno en este paquete.
