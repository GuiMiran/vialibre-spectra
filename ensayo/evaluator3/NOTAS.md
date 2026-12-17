# Evaluador fase 3 · notas y supuestos

Batería de caja negra para AC-017..AC-022 y la regresión AC-023. Escrita sin leer `app/` (solo la estructura de `app/rodalies/data/base-cat.json`). Fuentes: `specs/002-rodalies-en-vivo/spec.md`, `.spectra/14-rodalies.md`, `ensayo/HARNESS.md`.

## Ejecución
```
python ensayo/evaluator3/reserved/generar.py              # regenera los casos (opcional)
python ensayo/evaluator3/run_eval.py --candidate app [--out DIR] [--solo-fase3]
CANDIDATE_DIR=app python -m pytest ensayo/evaluator3/test_rodalies.py -q   # solo la fase 3
```
Requiere Python 3.11+, `pytest`, `playwright` y Chromium. La regresión ejecuta `evaluator/` y `evaluator2/` sin modificarlos.

## Infraestructura
- Servidor estático propio sobre `CANDIDATE_DIR`; se abre `rodalies/index.html`. Sin esa página, las pruebas quedan «sin evidencia».
- `page.route` intercepta cualquier URL que termine en `/posiciones` o `/retrasos` (incluida la URL por defecto del relé). Contadores independientes por ruta: la k-ésima petición recibe el turno k; tras el último se repite el último. `{"__status": 502}` simula la caída.
- `page.clock` congelado en T0 = 2026-12-17T08:00:00Z. Un turno avanza 20 s (BR-005) y, si no llega la petición, hasta 40 s más en pasos de 5 s (queda registrado en `ms_hasta_turno_2`).
- La selección de un tren se hace pulsando su `marcador`. Si la ficha no se abre, se despacha `click` sobre el elemento.

## Supuestos
1. **Forma de OP-006**: el número de tren, el `tripId` y el `stopId` son cadenas. `header.timestamp`, `vehicle.timestamp` y `arrival.time` son números en segundos. Si el feed real los da como cadenas, la app debería aceptar ambos; aquí no se prueba.
2. **Posiciones (BR-022)**: lat/lon salen de invertir la Mercator sobre el `x,y` de estaciones reales de `base-cat.json`. El valor esperado se recalcula hacia delante con `proyeccion`, con una tolerancia de ±1 unidad sobre `data-x`/`data-y`.
3. **«sin posición» (AC-017)**: HARNESS no define selector para `sinPosicion`. Se busca en el texto visible «N [tren|trenes] sin posición» o «sin posición: N». Si no aparece, la prueba se marca NOT_EVALUATED (sin evidencia) en vez de fallar. **Hueco del arnés**: se propone añadir un `data-testid` (p. ej. `sin-posicion`).
4. **AC-018**: «+26 min» se acepta en la fila de llegadas o en la ficha. «sin dato de retraso» se acepta en la ficha del tren o en el título o `aria-label` de su marcador. Con un tren a +26, uno sin dato y otro con delay 0 se espera `total-mapa` = 3 (BR-024), `total-retrasos` = 1 y `mediana` = 26, igual que la fase 1 (retrasos [0, 10] dan 10). Si la lista está plegada, antes se pulsa `expandir`.
5. **AC-019**: las dos observaciones del R8 están separadas 20 s y 0,3998 km en el plano (72 km/h ±5). La dirección es (0,6, −0,8). La extrapolación se comprueba midiendo el desplazamiento del marcador en 10 s tras la segunda observación: módulo ≥ 0,2 y coseno ≥ 0,9 con esa dirección. «calculando…» admite también «calculando...».
6. **Zona horaria**: BR-027 fija Europe/Madrid para la hora prevista. AC-022 se ejecuta con el navegador en UTC y espera 09:07 (no 08:07). BR-028 no fija zona para la cabecera, y BR-005 de la fase 1 usa la hora local del navegador (su prueba espera la HH:MM en UTC). Por eso AC-020 se ejecuta con el navegador en Europe/Madrid, donde las dos lecturas coinciden. **Ambigüedad de la spec**: conviene decir en BR-028 en qué zona va la HH:MM.
7. **AC-020**: los textos de BR-028 se comprueban literalmente, salvo espacios, mayúsculas y tildes. Hay dos cargas independientes, con edades de 180 s («En vivo…») y 181 s («Renfe no responde. Últimos datos…»), y la cabecera se lee sin avanzar el reloj. En la caída: tras un 502 en las dos rutas, `aviso-conexion` debe estar visible y los marcadores, conservados (±1 respecto a la proyección).
8. **AC-021**: el texto de `atribucion` debe contener el literal completo de BR-031 y los fragmentos del AC. Debe seguir visible tras un 502 (INV-012), y `banda-simulacion` no debe estar visible.
9. **AC-022**: el nombre de la próxima estación sale de `base-cat.json` (`estaciones[stopId].n`). Antes se selecciona un R11 que actúa de distractor.
10. **AC-023**: pasa si AC-001..AC-010 y AC-012..AC-016 pasan con el mismo candidato. AC-011 se calcula sobre AC-001..AC-022 con el mismo criterio de registro completo que la fase 2.

## Validación (SC-006)
Se validó contra un mock propio desechable en `/tmp` (no entregado), escrito solo desde la spec, y contra mutantes suyos que deben fallar:

| Mutante | Criterio | Prueba que lo detecta |
|---|---|---|
| no filtra Rodalies (C4 visible) | AC-017 | `test_ac017_posiciones` |
| proyección lineal (sin ln·tan) | AC-017 | `test_ac017_posiciones` (y 018/019/020/022) |
| R4 sin posición no se cuenta | AC-017 | `test_ac017_sin_posicion` |
| retraso desconocido = 0 | AC-018 | `test_ac018_retrasos` |
| desconocido en la lista de llegadas | AC-018 | `test_ac018_retrasos` |
| km/h en unidades del plano | AC-019 | `test_ac019_velocidad_estimada` |
| umbral de frescura 190 s | AC-020 | `test_ac020_frescura[ac020_181]` |
| 502 borra los trenes | AC-020 | `test_ac020_caida_502` |
| HH:MM en la zona del navegador | AC-022 | `test_ac022_linea_y_proxima` |
| `lin` = etiqueta completa | AC-017/022 | `test_ac017_posiciones`, `test_ac022_…` |
| atribución sin «no oficial» | AC-021 | `test_ac021_atribucion_y_modo` |

El mock sin mutar pasa las 9 pruebas.
