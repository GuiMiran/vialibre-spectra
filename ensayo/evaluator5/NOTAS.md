# Evaluador paquete 010 · notas y supuestos

Batería de caja negra para AC-031..AC-035 y la regresión AC-036. Escrita sin leer `app/` (solo la estructura de `app/rodalies/data/base-cat.json`). Fuentes: `specs/010-retrasos-rodalies/spec.md`, `.spectra/15-horario.md` y `ensayo/HARNESS.md` (ampliaciones de la fase 3 y del paquete 010). La infraestructura se copió de `evaluator3/test_rodalies.py`, sin importarla.

## Ejecución
```
python ensayo/evaluator5/reserved/generar.py                       # regenera los casos (opcional)
python ensayo/evaluator5/run_eval.py --candidate app --out DIR      # AC-001..AC-036 (unos 8 min)
python ensayo/evaluator5/run_eval.py --candidate app --out DIR --solo-010   # solo AC-031..AC-035
CANDIDATE_DIR=app python -m pytest ensayo/evaluator5/test_retrasos.py -q
```
La regresión ejecuta, sin modificarlos, `evaluator3/run_eval.py` (AC-001..AC-023; por dentro lanza `evaluator/` y `evaluator2/`) y `evaluator4/run_eval.py` (AC-028..AC-030). Cada uno escribe en `DIR/regresion-evaluator3/` y `DIR/regresion-evaluator4/`. Sus filas se copian tal cual a `results.json` y `results.md`.

## Infraestructura
- Hay un servidor estático propio sobre `CANDIDATE_DIR` y se abre `rodalies/index.html`. Si esa página no existe, todo queda «sin evidencia».
- El relé se intercepta igual que en evaluator3: cualquier URL que termine en `/posiciones` o `/retrasos`. El horario se intercepta en cualquier URL que termine en `horario-rodalies.json`, lo que incluye la de BR-032. `horario: null` en el caso equivale a una respuesta HTTP 404.
- El reloj se congela en T0 = 2026-12-18T12:40:00Z, que son las 13:40 en Europe/Madrid. **El navegador está en zona UTC** a propósito: la fecha de servicio (20261218) y la medianoche (2026-12-17T23:00Z) deben salir en Europe/Madrid, no en la zona del navegador ni en UTC. Con medianoche UTC, el caso AC-031 da −42 min en vez de +18.
- Tras la primera lectura del relé se espera la petición del horario y se sirve un turno más (+20 s, BR-005) antes de mirar. Así la prueba no depende de si el horario llega antes o después del primer pintado. El tiempo usado queda registrado en `ms_turno_extra`.
- Cada tren se lee por su `marcador`, que se pulsa para abrir la ficha, por la `fila-llegada` (antes se pulsa `expandir` si está visible), por `ficha` y por `ficha-retraso-fuente`.

## Casos (reserved/)
| Caso | Entrada | Esperado |
|---|---|---|
| ac031 | `5151V25426R2` sin delay, llegada 13:42 a 71802, programada 13:24 | `+18 min`, `grave`, en llegadas, «estimado con el horario oficial» |
| ac032 | `5151V25530R1` con delay 300 y horario que daría +18 | `+5 min` sin `+18`, `leve`, «publicado por Renfe», la ficha no dice «estimad» |
| ac033_404 | horario con HTTP 404; tren sin delay y tren de control con delay 420 | `desconocido`, «sin dato de retraso», fuera de llegadas; `horario-dia` ⊇ «Horario del día no disponible»; control `+7 min` |
| ac033_otrafecha | horario con `fecha` 20261217 que contiene el viaje | lo mismo; `horario-dia` ⊇ «Horario del 2026-12-17» |
| ac033_ausente | horario de hoy: un viaje ausente y otro sin su parada; tercer tren presente (+7) | los dos primeros `desconocido`; control `+7 min`; `horario-dia` muestra el 18/12 y no «no disponible» |
| ac034 | llegada 90 s antes de la programada (13:50) | «1 min adelantado» (no «2 min»), `normal`, fuera de llegadas |
| ac035 | etiqueta `R4-77528-PLATF.(1)`, tripId `5151V77528R4`, delay 600 | `data-tren="77528"`; la ficha muestra 77528 sin «PLATF»; la fila (si está) también |

## Supuestos
1. **Redondeo (BR-002/AC-034)**: el redondeo al minuto más cercano sigue el `Math.round` de JS, así que −1,5 da −1. El AC lo fija («1 min adelantado»).
2. **Textos**: se comparan sin tener en cuenta mayúsculas, tildes ni espacios. «+N min» se busca en la fila o en la ficha. La fuente se busca en `ficha-retraso-fuente` o, si no está, en el texto de la ficha. «sin dato de retraso» se busca en la ficha o en el título o `aria-label` del marcador.
3. **Día del horario válido (ac033_ausente)**: la spec solo fija el literal para otra fecha («Horario del AAAA-MM-DD»). Para el día válido se acepta cualquiera de estas formas: `2026-12-18`, `18/12/2026`, `18-12-2026`, `20261218` o «18 de diciembre».
4. **AC-033, «viaje o parada»**: los dos casos se cubren en la variante `ac033_ausente`. El tren de control demuestra que el horario sí se cargó.
5. **`data-ret-estimado`**: se registra en la evidencia, pero no se exige, porque ningún AC lo pide (solo HARNESS).
6. **AC-035**: «lista o marcador» se cumple con `data-tren="77528"` en el marcador o con el número en la fila. La ficha debe mostrarlo siempre.
7. **AC-036**: pasa si pasan AC-001..AC-030, salvo los agregados AC-011 y AC-023 **y salvo AC-024..AC-027**. Estos cuatro son del paquete 003 (`dev-server.js`, proxy local y CORS del Worker) y en `ensayo/` no hay batería de caja negra para ellos, así que quedan «sin evidencia». Con `--estricto-036` también se exigen, y AC-036 quedaría «sin evidencia». **Hueco**: conviene una batería para AC-024..AC-027 o sacarlos de la definición de AC-036.
8. **Fecha de servicio en el límite del día**: T0 cae a mediodía, y a esa hora la fecha en UTC y en Madrid coinciden. Por eso un candidato que valide `fecha` con la fecha UTC no se detecta. La medianoche UTC sí se detecta. No se prueban viajes que cruzan la medianoche (horas programadas ≥ 24 h en GTFS), porque la spec no los trata.

## Validación (mock desechable en /tmp, no entregado)
Se escribió un mock propio solo desde la spec y HARNESS, que pasa 7 de 7. Contra él se probaron estos mutantes:

| Mutante | Debe fallar | Detectado por |
|---|---|---|
| medianoche UTC en vez de Madrid | AC-031 | `test_ac031` (+ `ac033_ausente`, `test_ac034`) |
| estimado prioritario sobre `delay` | AC-032 | `test_ac032` |
| usar el horario de otra fecha | AC-033 | `test_ac033[ac033_otrafecha]` |
| parada ausente → primera parada del viaje | AC-033 | `test_ac033[ac033_ausente]` |
| `Math.floor` en vez de redondeo | AC-034 | `test_ac034` |
| número sacado de la etiqueta en bruto | AC-035 | `test_ac035` |

Cada mutante hizo fallar solo las pruebas previstas, y el resto siguió pasando.
