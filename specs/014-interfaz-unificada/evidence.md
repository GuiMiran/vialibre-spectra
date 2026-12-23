# Evidencia: 014-interfaz-unificada

Comprobaciones del constructor el 2026-12-23. No sustituyen a la evaluación independiente (T008, pendiente).

| Requisito | Regla | Tarea | Implementación | Comprobación | Estado |
|---|---|---|---|---|---|
| FR-060 · AC-053 | BR-045, INV-018 | T002 | `app/comun.css`, `scripts/build-preview.mjs` | `test/interfaz-014.test.mjs`: hojas y orden de bloques | pasa (constructor) |
| FR-061 · AC-053 | BR-045 | T003 | `nav.redes` en las dos páginas | prueba del selector; ida y vuelta en navegador | pasa (constructor) |
| AC-054 | BR-046 | T004 | `deployment/live/public/app.js` (`COL`, `CLASE`) | misma leyenda y mismos colores calculados en las dos vistas | pasa (constructor) |
| FR-062 · AC-055 | BR-047 | T003 | `app/app.js` (`avisoInicial`), páginas | prueba; sin elemento modal en el navegador | pasa (constructor) |
| FR-063 · AC-056 | BR-048 | T004 | `pintarCabecera`, `details` «Sobre los datos» | «Hora de Renfe corregida» visible con el detalle plegado | pasa (constructor) |
| AC-057 | BR-045 | T002, T007 | `app/comun.css` | medidas de abajo | pasa (constructor) |
| AC-058 | BR-045, BR-046 | T004 | `pintarLista`, `pintarFicha`, `pintarTipos`, `zona` | navegador: zona, filtro, preferencias tras recargar, Enter, Escape, GPS antiguo | pasa (constructor) |
| AC-059 | BR-048 | T003 | `app/rodalies/index.html` | prueba: contador, límites y mensajes fuera del pliegue | pasa (constructor) |
| FR-064 | BR-045 | T006 | `landing/` | captura nueva; AC-052 comprueba las cifras | pasa (constructor) |
| SC-018 | — | T007 | — | datos reales, abajo | pasa (constructor) |
| AC-008 (se conserva) | BR-008 | T003 | `app/index.html` | la batería independiente sigue pasando AC-008 en la vista de ensayo | pasa |

## Comandos
- `npm run test:release`: 49 pasan, 0 fallan. Ahora en serie: dos ficheros reconstruyen `dist/`.
- `python ensayo/evaluator6/run_eval.py --candidate app` (con toda la regresión): 37 pasan, 0 fallan, 4 sin evidencia (AC-024..AC-027, hueco anterior sin batería). Es el mismo resultado que antes del cambio.

## Datos reales (SC-018), build local, Chromium
| Vista | Tamaño | Trenes | Desplazamiento horizontal | Solapes entre leyenda, líneas y zoom | Selector |
|---|---|---|---|---|---|
| España | 375 × 812 | 116 | no | no | 44 px |
| España | 1366 × 768 | 116 | no | no | 44 px |
| Rodalies | 375 × 812 | 100 | no | no | 44 px |
| Rodalies | 1366 × 768 | 100 | no | no | 44 px |

Tampoco hay desplazamiento horizontal a 320, 768, 820 y 1024 px. Sin errores de consola en las cuatro medidas principales. Con respuestas simuladas en la prueba: fuente caída, posiciones antiguas, horario ausente y flota vacía muestran su estado propio.

Solapes entre marca, selector, estado, leyenda, líneas y zoom, medidos en 13 anchos de 320 a 1366 px con el mensaje de estado más largo: ninguno.

## Encontrado durante el cambio
- El día del horario se probó como DD/MM/AAAA y AC-033 lo rechazó; se mantiene AAAA-MM-DD en las dos vistas (DUDAS P14-04).
- En Rodalies, los nombres de estación se amontonaban al elegir un tren; ahora aparecen con zoom 5 o más.

## Límites
- Sin comprobar en un teléfono físico, en Safari ni con lector de pantalla.
- Los dos mapas siguen con código distinto (DUDAS P14-02).
- Sin desplegar en producción.

## Cambios protegidos
Este paquete no cambia ninguno. La rama parte del paquete 013 e incluye su cambio de `.github/workflows/horario.yml`, justificado en `specs/013-espana-frescura-horario/evidence.md`.
