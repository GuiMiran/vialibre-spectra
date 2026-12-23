# Evidencia: 013-espana-frescura-horario

**Estado**: candidato. Comprobación del constructor, **no independiente**. Evaluación independiente (T008) PENDIENTE; no hay batería de caja negra para la vista España.

| Requisito | Regla | Tarea | Implementación | Prueba | Resultado local |
|---|---|---|---|---|---|
| FR-055 · AC-048 · AC-049 | BR-042, INV-017 | T002, T005 | `deployment/live/lib/renfe.js` (`correctHeader`), `deployment/live/public/app.js` | `test/espana-013.test.mjs` | pasa |
| FR-056 | BR-043 | T003 | `ensayo/scripts/horario-nacional.mjs`, `.github/workflows/horario.yml` | `test/horario-nacional.test.mjs` | sin ejecutar en local (falta `zip` en Windows); se ejecuta en el CI de la PR. Generador probado en local con el GTFS real |
| FR-057 · AC-050 · AC-051 | BR-043, BR-044 | T004 | `deployment/live/lib/horario.js`, `deployment/server.mjs` | `test/espana-013.test.mjs` | pasa |
| FR-058 | BR-044 | T002 | `deployment/live/lib/renfe.js` (`productCode`) | `test/espana-013.test.mjs` | pasa |
| FR-059 · AC-052 | — | T006 | `landing/index.html`, `landing/cifras.json` | `test/espana-013.test.mjs` | pasa |
| SC-017 | — | T007 | — | Comprobación manual | pasa en local |

`npm run test:release`: 34 pasan, 0 fallan (26 anteriores y 8 nuevas).

## Comprobación con datos reales (2026-12-23, 12:22 CET, servidor local)
- GTFS de Renfe del 2026-12-23: 1793 viajes (fecha y víspera), 1006 estaciones, 94 994 bytes comprimidos.
- 118 trenes: 118 recientes (antes 0) y 117 clasificados (99 %, antes 0). 108 con itinerario confirmado; en 9 la parada publicada no está en su itinerario y se dice.
- Cabecera: publicada 11:22:11, corregida a 12:22:11; la de retrasos, 12:22:12.
- Rodalies siguió funcionando en la misma construcción: 99 trenes.
- El horario se leyó de un fichero local: la rama `datos-horario` aún no contiene el nacional.

## Límites
- La causa del desfase se deduce de `Last-Modified` y de la cabecera de retrasos; Renfe no la documenta. La corrección de verano (2 h) no se ha observado, solo probado con datos sintéticos.
- El GTFS del 2026-12-23 no contiene ninguna ruta «ALVIA»: ese filtro marca 0 aunque el horario esté al día.
- La vista España necesita que `horario.yml` se ejecute una vez en `main` tras el merge; hasta entonces los trenes siguen «Sin clasificar» (BR-044).

## Cambios protegidos
- `.github/workflows/horario.yml`: genera también el horario nacional, sin bloquear Rodalies si falla, y añade `vercel.json` a la rama de datos para que no intente desplegarse.

## Revisión
Pendiente: GuiMiran.
