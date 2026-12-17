# Notas del evaluador AG-002: supuestos al interpretar los AC

Fuentes leídas: `specs/` 00 a 11, `HARNESS.md` y `fixtures/LEEME.md` (solo el formato). No he leído `candidate/` ni he reutilizado los fixtures de desarrollo. Los datos están en `reserved/` y se generan con `reserved/generar.py`.

## Supuestos generales
- **Reloj.** Antes de abrir la página se llama a `page.clock.install(T0)` + `pause_at(T0)`, con T0 = 2027-03-08T09:00:00Z. El tiempo solo avanza con `run_for`, y los turnos de actualización son exactamente de 20 s. Por eso la k-ésima respuesta de `/api/estado` corresponde a T0 + 20·k s, y sus `hora`, `flotaHora`, `generado` y `ts` son absolutos.
- **Zona horaria.** Los contextos usan `timezone_id="UTC"` y `locale="es-ES"`. Se espera que HH:MM coincida con la hora UTC de `flotaHora`. La spec no fija la zona horaria.
- **Pintado.** Para pintar se avanzan unos 100–300 ms de reloj falso, que disparan timers y `requestAnimationFrame`. La excepción es AC-006 (ver abajo).
- **Visibilidad.** Un init script redefine `document.visibilityState` y `document.hidden`. `window.__evalSetVisibility('hidden'|'visible')` lanza `visibilitychange` (con bubbles) sobre `document`.
- **Qué cuenta como visible.** Un marcador o una fila se considera visible si no tiene un ancestro `[hidden]` y si `checkVisibility()` es verdadero. Un panel, aviso o ficha está oculto si no existe, tiene `hidden`, `display:none` o `visibility:hidden`.
- **Aviso inicial.** En todas las pruebas salvo AC-008 se cierra con `cerrar-aviso` si aparece, para que no tape los controles.
- **`/api/red`.** Devuelve la geometría de la última versión servida en `/api/estado`. Si la URL trae la versión en la query (p. ej. `?v=r2`), se usa esa.
- **Los totales son solo dígitos.** Se comparan como cadena exacta (`"2"`, `"10"`), tal como dice HARNESS.

## Supuestos por criterio
- **AC-001.** «Se pinta la base» se comprueba así: en el SVG aparecen las 5 trayectorias `land` (las 6 primeras coordenadas de cada una como subsecuencia numérica de algún `path d`). Las etiquetas `principales` solo se registran, no se exigen. La geometría de red se busca como `<line x1 y1 x2 y2>`, o como secuencia de 4 números consecutivos en `path`/`polyline` (en cualquier sentido). El reemplazo exige que los 3 segmentos r2 estén presentes y que el segmento r1 no lo esté. «Se consulta la red dos veces» se toma como exactamente 2 peticiones con la secuencia r1, r1, r2.
- **AC-002.** Se exige exactamente 1 consulta en el turno visible y 0 en los 40 s ocultos. Al volver se exige al menos 1 consulta dentro del primer segundo de reloj falso: «de inmediato» admite un `setTimeout(0)`.
- **AC-003.** «Dejar solo AVE» consiste en pulsar los `filtro-tipo` habilitados con `aria-pressed="true"` que no sean `ave`. El desconocido es `p=77`. Además de lo literal, se comprueba INV-005 (traza del AC): cambiar solo la zona no altera marcadores, `total-mapa` ni `total-retrasos`. También se comprueba que `total-mapa`=2. Tras `reload()` en el mismo contexto se exige `aria-pressed=true` solo en `ave`, zona `cat` y la misma fila.
- **AC-004.** Todos los trenes son AVE con destino Madrid y zona «Toda España». Los niveles se leen de `data-nivel`. La lista debe ser exactamente [15, 14, 5].
- **AC-005.** «Velocidad 3» significa `kmh: 3`. La fila se enfoca y se pulsa Enter. «El mapa se centra» significa que el centro del `viewBox` queda a ≤ max(15, 5 % del ancho del viewBox) unidades de (x, y) del tren, tras 1,5 s de reloj para permitir animación. La ficha debe contener los textos «23:55», «00:10» y «Parado».
- **AC-006.** Sin `generado` (desfase 0), para que la edad dependa solo del reloj del navegador. La primera vista se lee **sin avanzar el reloj**, con edad exacta de 180 s. Si la cabecera está vacía se avanza un fotograma (16 ms) y queda anotado en la evidencia. «Se vuelve a pintar» se consigue con el turno de 20 s: la segunda instantánea trae `hora` = T0−161 s, y en T0+20 s la edad es 181 s. Una prueba adicional carga directamente con edad 181 s. Los textos aceptados son «En vivo» y «Últimos datos» (sin distinguir mayúsculas). HH:MM se toma de `flotaHora` (08:56 y 08:58), no de `hora`.
- **AC-007.** Los tres casos se evalúan a la vez con tres trenes en la misma instantánea, x=400, y=250, vx=2, vy=0 y `ts` tal que dt = −1, +10 y +61 s. El `generado` vale T0 (desfase 0). Se lee `data-x`/`data-y` tras 100 ms de reloj, con tolerancia de ±1 unidad. Se supone que `data-x` refleja el objetivo extrapolado sin suavizado diferido. Si el candidato interpola hacia el objetivo con retardo, puede fallar. El movimiento reducido se prueba con `emulate_media(reduced_motion="reduce")` sobre la misma instantánea, y se espera x=400 en los tres.
- **AC-008.** Se marca `omitir-aviso` y se recarga **sin pulsar cerrar**, siguiendo el texto literal del AC. Un candidato que solo guarde la preferencia al cerrar fallaría esta prueba.
- **AC-009.** La secuencia es 200 → 503 → 200 en turnos de 20 s, con trenes sin velocidad (posición fija). Tras el 503 se exigen las mismas posiciones (±0,5) y el aviso visible. Tras la recuperación se exigen posiciones nuevas, el aviso oculto y la cabecera «En vivo».
- **AC-010.** Las 13 llegadas son AVE con destino Madrid y zona «Toda España» por defecto («en una zona»). Se prueba con un contexto nuevo por ancho (760 y 1280 px de viewport). Primero se cuentan las filas visibles, luego se pulsa `expandir` y se exigen 13. El indicador central se prueba con una instantánea aparte, AVE con retrasos 0 y 10, y se espera `mediana` = «10».
- **AC-011.** Lo cubre `run_eval.py`. Cada prueba registra entrada, esperado y observado en `evidence.jsonl`, y se cruza con el `junit.xml` de pytest. El estado de cada criterio se calcula así:
  - **pasa**: todas sus pruebas pasan;
  - **falla**: alguna prueba falla, sea por aserción o por error durante la prueba;
  - **sin evidencia**: no hay candidato, la preparación falló o la prueba se omitió.

  AC-011 pasa si todos los criterios AC-001..AC-010 tienen un registro completo. Si no se ejecutó nada, queda «sin evidencia».

## Lagunas de spec detectadas (no son defectos del candidato)
- El reintento de `/api/red` para la misma versión tras un error es una propuesta. No se prueba.
- El texto exacto del aviso de conexión y de la lista vacía no está especificado. No se comprueba el texto.
- La zona horaria de HH:MM no está definida. Se asume UTC (ver arriba).
- No se dice si la ficha debe mostrar el número de tren ni el origen o destino. Solo se registran en la evidencia.
