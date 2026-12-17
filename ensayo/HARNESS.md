# Contrato del arnés de ensayo (no es parte del producto)

Lo comparten el reconstructor y el evaluador para poder probar la app como caja negra.

## Ejecución
- La app es estática: `candidate/index.html` + JS/CSS, HTML/CSS/JS vanilla y SVG, sin dependencias ni build.
- Llama a `/api/base`, `/api/red` y `/api/estado` con rutas absolutas. El evaluador las intercepta.
- Usa APIs estándar que el evaluador puede controlar: `Date.now()`, `setInterval`/`setTimeout`, `requestAnimationFrame`, `document.visibilityState` + `visibilitychange`, `localStorage`, `matchMedia('(prefers-reduced-motion: reduce)')`, `innerWidth`.

## Selectores `data-testid`
| testid | Qué es |
|---|---|
| `mapa` | El `<svg>` del mapa; su `viewBox` refleja zoom y centrado |
| `marcador` | Un marcador por tren dibujado; atributos `data-tren` (número), `data-nivel` (`normal`/`leve`/`grave`), `data-x` y `data-y` (posición dibujada actual en el plano) |
| `cabecera` | Texto de frescura de datos |
| `aviso-conexion` | Aviso de fallo de conexión; oculto con `hidden` o `display:none` cuando no aplica |
| `filtro-tipo` | Un control por producto con `data-tipo` ∈ `ave, avlo, avant, alvia, ld, md, iryo, ouigo` y `aria-pressed` (`true`/`false`); iryo y ouigo `disabled` |
| `zona` | `<select>` con valores `todo, mad, cat, val, and, gal, norte` |
| `fila-llegada` | Una `<li>` por fila visible, `data-tren`, `tabindex="0"` |
| `expandir` | Botón para mostrar todas las filas |
| `lista-vacia` | Mensaje de lista vacía |
| `total-mapa` | Número de trenes en el mapa (solo dígitos) |
| `total-retrasos` | Número de trenes con retraso ≥5 (solo dígitos) |
| `mediana` | Indicador central en minutos (solo dígitos) |
| `ficha` | Panel de ficha; oculto cuando no hay selección |
| `cerrar-ficha` | Botón de cerrar ficha |
| `aviso-inicial` | Aviso de primera visita |
| `omitir-aviso` | Checkbox «no volver a mostrar» |
| `cerrar-aviso` | Botón para cerrar el aviso inicial |
