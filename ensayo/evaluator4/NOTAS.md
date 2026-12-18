# Evaluador paquete 004 · notas y supuestos

Batería de caja negra para AC-028..AC-030 (rutas de Rodalies clicables). Escrita sin leer `app/*.js`, `app/rodalies/*.js|*.css` ni el HTML (solo el DOM en ejecución) y sin leer más de `base-cat.json` que las claves y el color de `lineas`. Fuentes: `specs/004-rutas-rodalies/spec.md` (FR-018..FR-020, AC-028..AC-030), `ensayo/HARNESS.md`.

## Ejecución
```
python ensayo/evaluator4/reserved/generar.py          # regenera reserved/rutas.json (opcional)
python ensayo/evaluator4/run_eval.py --candidate app --out ensayo/resultados-004
CANDIDATE_DIR=app python -m pytest ensayo/evaluator4/test_rutas.py -q
```

## Infraestructura (reutilizada de evaluator3, copiada)
- Servidor estático sobre `CANDIDATE_DIR` (por defecto `<repo>/app`); se abre `rodalies/index.html`. Sin esa página, todo «sin evidencia».
- `page.route` sobre cualquier URL que termine en `/posiciones` o `/retrasos`. Caso propio `reserved/rutas.json`: tres trenes con posición en R1 (Mataró), R2 (Barcelona-Sants) y R4 (Terrassa Estació del Nord), lat/lon obtenidas invirtiendo la Mercator sobre estaciones de `base-cat.json`.
- `page.clock` congelado en T0 = 2026-12-17T08:00:00Z; navegador en Europe/Madrid (la hora no interviene en estos AC).

## Supuestos
1. **Líneas esperadas (AC-028)**: se leen en tiempo de prueba de `CANDIDATE_DIR/rodalies/data/base-cat.json` (`lineas`: claves y `color`). Si falta, se usa la copia congelada en `reserved/rutas.json`.
2. **Botón de una línea**: elemento `<button>` o `[role=button]` fuera de los marcadores cuyo nombre accesible (aria-label > aria-labelledby > texto > title) contiene la clave como token aislado: «R1» no casa con «R11» ni con «R1-25821», «R2» no casa con «R2S». Si hay varios, se prefiere el visible y con `aria-pressed`.
3. **«En la leyenda»**: HARNESS no define selector para la leyenda; no se exige un contenedor concreto. Se registran los ancestros del botón como evidencia. **Hueco del arnés**: proponer `data-testid="leyenda"` y `data-testid="linea"` con `data-linea`.
4. **Color**: pasa si el color de `base-cat.json` aparece en algún color computado del botón, de sus descendientes o de sus `::before/::after` (color, fondo, bordes, outline, fill, stroke, box-shadow), en `style`, `fill`/`stroke`/`data-color`, o en `--color`/`--linea`. No se comprueba contraste.
5. **Trazado (AC-029/030)**: «elemento con geometría» = `path[d]`, `polyline/polygon[points]`, `line`, `circle`, `ellipse` o `rect` dentro de `#capa-ruta` con `getBBox` de anchura o altura > 0. «Vaciar» = ningún elemento con geometría (se registra además `childElementCount`). No se verifica que el trazado coincida punto a punto con `lineas.R1.puntos`; la firma (`d`/`points`) queda en la evidencia.
6. **Sustitución (R1 → R2)**: el conjunto de firmas tras R2 debe ser distinto y disjunto del de R1, y solo R2 con `aria-pressed=true` entre todos los botones de línea encontrados.
7. **Trenes intactos (FR-020)**: se compara el número de `[data-testid=marcador]` visibles antes y después de cada acción (no posiciones ni atributos).
8. **Escape (FR-020)**: se pulsa en la página con el foco donde lo deja el último clic (el botón de R1).

## Validación con mutantes (mock desechable en /tmp/mock4, no versionado)
Mock correcto: 5/5 pasan. Mutantes, todos detectados: `falta_boton` (sin R15) → AC-028; `sin_color` → AC-028; `no_limpia_repulsar` → AC-030 repulsar; `acumula` (R2 no borra R1) → AC-030 sustituir; `no_limpia_escape` → AC-030 Escape; `oculta_trenes` → AC-029 y AC-030.

## Observaciones del candidato (no afectan al veredicto)
- Los nombres accesibles son «Mostrar recorrido de la linea R1»: «linea» sin tilde.
