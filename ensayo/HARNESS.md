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

## Ampliación fase 3 · modo Rodalies
| testid | Qué es |
|---|---|
| `marcador` | Además, `data-nivel="desconocido"` para trenes con `retDesconocido` y `data-linea` (p. ej. `R2`) |
| `filtro-tipo` | Además `data-tipo="rod"` (solo en modo Rodalies) |
| `ficha-linea` | Línea del tren seleccionado (texto, p. ej. `R2`) |
| `ficha-proxima` | Nombre de la próxima estación y, si existe, su hora HH:MM |
| `ficha-velocidad` | Texto de velocidad de la ficha (`NN km/h`, `Parado` o `calculando…`) |
| `atribucion` | Texto de atribución de BR-031 |
| `banda-simulacion` | Banda de simulación; no debe existir en modo Rodalies |

La página de Rodalies es `app/rodalies/index.html`. Lee el relé en la URL de `VIALIBRE_CONFIG.rele` (por defecto `https://vialibre-rele.guidomirandamercado.workers.dev`), rutas `/posiciones` y `/retrasos`.

## Ampliación paquete 010 · retraso estimado
| testid | Qué es |
|---|---|
| `ficha-retraso-fuente` | En la ficha: «estimado con el horario oficial» o «publicado por Renfe» (vacío u oculto si no hay retraso) |
| `horario-dia` | Texto visible con el día del horario cargado o «Horario del día no disponible» |
| `marcador` | Además `data-ret-estimado="true"` cuando el retraso es estimado |

El horario se lee de `VIALIBRE_CONFIG.horario` (por defecto la URL de raw.githubusercontent.com de BR-032); las pruebas pueden interceptarla con `page.route`.

## Ampliación paquete 011 · coherencia
| testid | Qué es |
|---|---|
| `marcador` | Además `data-ret-incoherente="true"` cuando el retraso es incoherente (BR-038/BR-039) |
| `incoherentes` | Texto «N con dato incoherente»; oculto o vacío si N = 0 |

## Ampliación paquete 012 · landing
| testid | Qué es |
|---|---|
| `cta-demo` | Enlace a `/rodalies/` (Rodalies en vivo) |
| `cta-espana` | Enlace a `/espana/` (AV, larga y media distancia en vivo) |
| `cta-repo` | Enlace al repositorio |
| `funcion` | Una tarjeta por cosa que hace la app |
| `problema` | Una tarjeta por problema del caso de estudio (4), cada una con un enlace a su evidencia |
| `limites` | Bloque «Lo que no es» |
| `atribucion` | Bloque de datos y créditos |
| `[data-cifra]` | Cada cifra; su clave está en `landing/cifras.json` |

La landing es `landing/index.html`; `scripts/build-preview.mjs` la publica en `/`, la vista nacional en `/espana/` y Rodalies en `/rodalies/`.

## Ampliación paquete 014 · interfaz común
Vistas publicadas (`dist/` tras `node scripts/build-preview.mjs`): `/espana/` y `/rodalies/`. España lee `/api/base`, `/api/red` y `/api/estado`.

| testid | Qué es |
|---|---|
| `aviso-uso` | Línea permanente: app no oficial y sin función de seguridad |
| `sobre-datos` | `<details>` con los datos técnicos y créditos |
| `nota-estado` | España: día del horario y, si procede, «Hora de Renfe corregida» |
| `zona-nota` | España: aviso de trenes con retraso cuyo destino no tiene provincia conocida; oculto si no hay |
| `vigilancia-detalle` | Rodalies: `<details>` con los avisos y su revisión |
| `marcador` | En España, un `<g>` con `data-n`, `data-nivel` y `data-antiguo` (`true`/`false`) |

El selector de red es `nav[aria-label="Red ferroviaria"]`, con `aria-current="page"` en la red actual. `aviso-inicial` solo existe en `app/index.html`.
En España, `cabecera`, `total-*`, `mediana`, `filtro-tipo`, `zona`, `fila-llegada` (con `data-n`), `ficha`, `cerrar-ficha`, `expandir` y `lista-vacia` significan lo mismo que en Rodalies.
