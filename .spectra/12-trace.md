# SPECTRA-TRACE

Iteración 2 (17/12/2026). Specs v0.2 completadas con la app de referencia en producción. Ensayo 1: un agente reconstructor con contexto limpio generó el candidato solo desde las capas 00–11 (≈10 min, 1.381 líneas, 32 dudas registradas). Un evaluador independiente, sin ver el código, escribió 14 pruebas de caja negra con casos reservados (validadas con un mutante: 7 fallos en 6 criterios). Resultado: 11/11 criterios pasan.

| Requisito | Evidencia de referencia | Criterios | Estado |
|---|---|---|---|
| BR-001 | app.js · cargarBase, cargarRed, actualizar | AC-001 | Pasa (ensayo 1) |
| BR-002 a BR-004 | app.js · nivel, visibles, enZona, pintarLista | AC-003, AC-004, AC-010 | Pasa (ensayo 1) |
| BR-005 | app.js · actualizar, pintarCabecera, arranque | AC-002, AC-006, AC-009 | Pasa (ensayo 1) |
| BR-006 y BR-010 | app.js · pintarFicha, seleccionar, addMin, eventos SVG | AC-005 | Pasa (ensayo 1) |
| BR-007 | app.js · objetivo | AC-007 | Pasa (ensayo 1) |
| BR-008 | app.js · guardado y portada | AC-003, AC-008 | Pasa (ensayo 1) |
| BR-009 | app.js · pintarLista | AC-010 | Pasa (ensayo 1) |
| WF-003 | Protocolo del ensayo | AC-011 | Pasa (ensayo 1) |

**Traza inversa de referencia:** cartografía → BR-001, temporización y frescura → BR-005, ficha → BR-006, interpolación visual → BR-007, preferencias → BR-008, lista → BR-003 y BR-009. El candidato documenta en TRAZA.md la función que implementa cada regla.

**Brechas:** fuente real y contrato completo del servidor; mensaje de reintento inconsistente con el intervalo; reintento de geometría tras fallo para la misma versión; comportamiento ante respuestas concurrentes o fuera de orden y marcas malformadas; verificación de detalles cartográficos, gestos y accesibilidad con un candidato. No se muestra un panel operativo de incidencias Adif en el código examinado.

| BR-021 a BR-031 (capa 14) | specs/002-rodalies-en-vivo · app/rodalies/adaptador.js | AC-017..AC-023 | Pasa en local (ensayo 3); CI pendiente |

| BR-038..041, INV-015..016 | Change 011, scripts/build-preview.mjs, deployment/server.mjs, api, docs/deployment-011.md | AC-037..039 | 22 pruebas constructor pasan en local; CI y preview independiente PENDING |
