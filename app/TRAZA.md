# Trazabilidad (AG-001)

Funciones en `app.js` salvo indicación. Selectores según HARNESS.md.

## Reglas de dominio

| Regla | Implementación |
|---|---|
| BR-001 | `cargarBase` (OP-001 al arrancar, error no bloquea), `aplicarInstantanea` (detecta versión `red` distinta → `cargarRed`), `cargarRed` (reemplaza `S.red` solo con respuesta válida; ver DUDAS D-02/D-03), `pintarBase`, `pintarRed`. Capas separadas `#capa-base`, `#capa-red`, `#capa-trenes` en `index.html`. |
| BR-002 | `nivel` (normal/leve/grave → `data-nivel`), `durTxt` («En hora», «N min adelantado»), colores en `style.css` (`.tren.normal/.leve/.grave`). |
| BR-003 | `filasLlegadas` (tipo activo, ret ≥ 5, `enZona`, orden descendente estable), `limiteFilas` (6 si `innerWidth` ≤ 760, si no 12), `pintarLista` + botón `expandir`. Zona solo repinta lista (listener de `zona` en `arrancar`). |
| BR-004 | `TIPOS`, `TIPO_POR_PROD`, `tipoDe`, `esActivo`; `pintarChips` (iryo/ouigo `disabled`, «sin datos»); desconocidos excluidos en `pintarTrenes`, `filasLlegadas`, `totales`. |
| BR-005 | `actualizar` (fetch `/api/estado`), `setInterval` de 20 s con `visibilityState === 'visible'` y listener `visibilitychange` en `arrancar`; `frescura` + `pintarCabecera` (edad = `Date.now()` − `fuentes.renfe.hora`, umbral 180 s, HH:MM de `flotaHora` con `hhmmDe`); aviso `aviso-conexion`. |
| BR-006 | `pintarFicha`, `velocidadTxt` («calculando…», «Parado» < 4), `addMin`/`llegadaEstimada` (programada + máx(0, ret) mód 1440), siguiente hora si `hs` y `ant !== sig`. |
| BR-007 | `relojServidor` (`Date.now()` + `S.desfase`), desfase en `aplicarInstantanea`, `objetivo` (dt acotado 0…60 s, movimiento reducido / velocidad nula → observado), `fotograma`/`animar` (`requestAnimationFrame`, se detiene oculta), `posicionar` (`data-x`, `data-y`). |
| BR-008 | `leer`/`guardar` (try/catch), `cargarPreferencias`, `alternarTipo`, listener de `zona`, `avisoInicial` (checkbox `omitir-aviso` guarda al cambiar). |
| BR-009 | `totales` (tipos activos en toda la flota, recuento ≥ 5, mediana = elemento `floor(n/2)` de max(0, ret) ordenado, 0 si vacío) → `total-mapa`, `total-retrasos`, `mediana`. |
| BR-010 | `vistaBase`, `aplicarVB` (ancho acotado base/64…base×1,05), `zoom`, `centrar`, `restablecer`, `instalarGestos` (rueda, arrastre, pinza con Pointer Events), `instalarTeclado` (Escape, +, −, 0, Enter en fila), `seleccionar`, clic en fila (listener de `#lista`), `cerrar-ficha`. |

## Invariantes

| Invariante | Implementación |
|---|---|
| INV-001 | `filasLlegadas` es la única fuente de filas de `pintarLista`; filtra `esActivo`, `ret >= 5`, `enZona`. |
| INV-002 | `objetivo`: `dt = max(0, min(60, (relojServidor − ts)/1000))`. |
| INV-003 | `frescura`: «vivo» solo si no hay fallo de conexión, `ok !== false`, `hora` parseable y edad ≤ 180 s; en otro caso texto «Renfe no responde…» (`pintarCabecera`). |
| INV-004 | `addMin` con `% 1440` y `Math.max(0, ret)`. |
| INV-005 | El listener de `zona` solo llama a `pintarLista`; `totales` y `pintarTrenes` no consultan la zona. |

## Contratos y políticas

| Elemento | Implementación |
|---|---|
| OP-001 | `cargarBase`, `pintarBase` (`land`, `corr`, `principales`). |
| OP-002 | `cargarRed`, `redValida`, `pintarRed` (`#capa-red[data-version]`). |
| OP-003 | `actualizar`, `aplicarInstantanea` (números de tren como cadena), `pintarEstaciones` (`est`), `#sinpos` (`sinPosicion`). |
| OP-004 | `filasLlegadas`, `totales`, `pintarLista` (mensajes vacíos de `lista-vacia`). |
| POL-001 | `nivel`. |
| POL-002 | `normalizar`, `enZona`, `ZONAS`. |
| POL-003 | `actualizar` (`.catch` → `S.falloConexion`), `frescura`, `pintarCabecera`. |
| POL-004 | `objetivo` (`S.reducido` desde `matchMedia('(prefers-reduced-motion: reduce)')`, con listener de cambio en `arrancar`). |
| POL-005 | `aplicarInstantanea` (`s.red !== S.redVersion`). |

## Criterios de aceptación (observables con HARNESS.md)

| AC | Cómo se observa | Implementación |
|---|---|---|
| AC-001 | Peticiones a `/api/red` (2 con r1, r1, r2); líneas en `#capa-red` reemplazadas. | `aplicarInstantanea`, `cargarRed`, `pintarRed`, `pintarBase`. |
| AC-002 | Recuento de `/api/estado`: arranque, turno visible a 20 s, 0 en oculto, 1 al volver. | `setInterval` + `visibilitychange` en `arrancar`. |
| AC-003 | `filtro-tipo[aria-pressed]`, `zona`, `fila-llegada`, `marcador`, `total-retrasos`; persistencia tras recarga. | `alternarTipo`, listener de `zona`, `cargarPreferencias`, `filasLlegadas`, `totales`. |
| AC-004 | `marcador[data-nivel]`, orden de `fila-llegada[data-tren]`. | `nivel`, `filasLlegadas`. |
| AC-005 | Enter en `fila-llegada` → `mapa[viewBox]` centrado, `ficha` con 23:55, 00:10, «Parado»; `cerrar-ficha` oculta. | `instalarTeclado`, `seleccionar`, `centrar`, `pintarFicha`. |
| AC-006 | Texto de `cabecera` a 180 s («En vivo…») y 181 s («Renfe no responde…»). | `frescura`, `pintarCabecera` (repintado por instantánea y cada 1 s). |
| AC-007 | `marcador[data-x]` = 400, 420, 520 y 400 (reducido). | `objetivo`, `posicionar`, `fotograma`. |
| AC-008 | `aviso-inicial` visible en primera visita, oculto tras marcar `omitir-aviso` y recargar. | `avisoInicial`. |
| AC-009 | Tras 503: `marcador` se conservan y `aviso-conexion` visible; tras respuesta fresca: aviso oculto y cabecera en vivo. | `actualizar` (catch sin tocar `S.trenes`), `aplicarInstantanea`, `pintarCabecera`. |
| AC-010 | 6 / 12 `fila-llegada` según `innerWidth`, 13 tras `expandir`; `mediana` = 10 con [0, 10]. | `limiteFilas`, `pintarLista`, `totales`. |
| AC-011 | Fuera del alcance de AG-001 (lo ejecuta AG-002). | — |

## Ficheros

- `index.html`: estructura y `data-testid`.
- `app.js`: toda la lógica.
- `style.css`: tema oscuro (#16202A), diseño adaptable (≤ 760 px apila mapa y panel).
- `dev-server.js`: servidor de desarrollo con fixtures y marcas reescritas.

## Fase 2 — Vigilancia (13-vigilancia.md)

`vigilante.js` es un módulo puro: sin DOM, red ni almacenamiento, y sin mutar sus entradas. Se carga antes de `app.js` y expone `window.Vigilante` (y `module.exports` en Node). La integración con la vista está en `app.js`, sección «Vigilancia».

| Elemento | Implementación |
|---|---|
| BR-011 | `vigilante.js`: `evaluar` (historial por tren de `UMBRALES.historial` = 30 observaciones, solo en memoria, `observar`). `app.js`: `vigilar(s)` llamado en `aplicarInstantanea` (instantánea válida) y en el `catch` de `actualizar` (`vigilar(null)`). `S.vig.historial` no se persiste. |
| BR-012 | `paradoFuera`, `detectarParado`, `masCercana` (racha con `kmh` < 4, ≥ 300 s entre primer y último `ts`, ≥ 3 `ts` distintos, > 15 u de toda estación). |
| BR-013 | `detectarCongelado` (mismo `ts` durante > 300 s del reloj del servidor, `kmh` ≥ 4 en la última). |
| BR-014 | `detectarSalto` (distancia / Δt entre observaciones consecutivas con `ts` distinto > 3 u/s). |
| BR-015 | `detectarFuente` (aviso global `tren: null`, racha de fuente caída o antigua > 600 s; estado como POL-003). |
| BR-016 | `vigente`, `anadir`, `resolver` (un aviso vigente por tren y tipo; evidencia acumulada; «resuelto sin revisión» que se conserva). |
| BR-017 | `abrir` (tipo, tren, producto, origen, destino, `primera`, `ultima`), `explicar` (texto desde la evidencia). Vista: `actualizarAviso`, `textoEvidencia`. |
| BR-018 | `registrarRevision` (operador obligatorio, hora del navegador, evidencia vigente, entradas que solo se añaden, corrección con `corrige`). Vista: `revisar`, input `operador`, `nota`, `confirmar`, `descartar`, botón «Corregir decisión». |
| BR-019 | `cargarRegistro` / `persistir` (`localStorage` `vialibre.vigilancia`, fallos con mensaje en `#vig-msg`); `exportarRegistro`. |
| BR-020 | `seleccionarAviso` (clic o Enter en `aviso` → `seleccionar(n, true)`, con centrado como BR-010); teclado en `instalarTeclado`. |
| INV-006 | `abrir` siempre recibe ≥ 1 evidencia con `hora` y valores; `consistencia` descarta avisos sin evidencia. |
| INV-007 | `evaluar` clona `historial` y `registro` y solo lee la instantánea; `vigilar` se ejecuta tras `pintarTodo` y no toca `S.trenes`, `S.activos`, `S.zona` ni la lista. Comprobado: totales, filas, marcadores y cabecera son idénticos con `vigilante.js` bloqueado. |
| INV-008 | Solo `registrarRevision` pone `confirmado`/`descartado`; `resolver` nunca pisa una decisión; `consistencia` al cargar. |
| INV-009 | Plantillas de `explicar`, `NOMBRES`, `ESTADOS` y textos del panel sin «accidente» ni «emergencia» ni causas. Texto fijo `aviso-limites`. |
| OP-005 | `Vigilante.exportar` (`avisos` con id, tipo, tren, estado, evidencias, explicación; `revisiones` con aviso, decisión, operador, nota, hora) + `exportarRegistro` (descarga JSON, error en el panel). |
| POL-006 | `Vigilante.ordenar` (abiertos primero, luego `primera` ascendente), usado en `pintarAvisos` y en `exportar`. |
| POL-007 | `UMBRALES` (constante congelada única en `vigilante.js`), mostrados en `#vig-umbrales`. |
| EVT-006 | `abrir` → `cambios.abiertos`; `pintarAvisos` actualiza `contador-avisos`; `marcarAvisosMapa` y `pintarTrenes` marcan con `.con-aviso` y `data-aviso`. |
| EVT-007 | `revisar` → `registrarRevision` → `pintarAvisos` → `marcarAvisosMapa` (quita la marca si no quedan avisos abiertos del tren). |
| EVT-008 | `resolver` (abierto → resuelto, `resuelto` = hora del servidor). |
| AG-003 / SK-005 | `Vigilante.evaluar(historial, registro, instantanea, relojServidorMs, { ahoraNavegador, falloConsulta })` → `{ historial, registro, cambios }`. |
| SK-006 | `Vigilante.registrarRevision(registro, avisoId, decision, operador, nota, ahoraMs)`. |
| WF-004 | `actualizar` → `aplicarInstantanea` → `vigilar` → `pintarAvisos` / `marcarAvisosMapa` → operador → `revisar` → `exportarRegistro`. |

### Criterios de aceptación de fase 2

| AC | Cómo se observa | Implementación |
|---|---|---|
| AC-012 | Un `aviso[data-tipo=parado][data-tren=…]` con 3 `evidencia` y una `explicacion` que nombra la estación más cercana; ninguno para el tren a 10 u. | `detectarParado`, `explicar`. |
| AC-013 | `aviso[data-tipo=salto]` del primer tren y `aviso[data-tipo=congelado]` del segundo. | `detectarSalto`, `detectarCongelado`. |
| AC-014 | El mismo aviso (sin duplicar) con 5 `evidencia` y `data-estado=resuelto` tras `kmh` 60. | `vigente`, `anadir`, `resolver`. |
| AC-015 | Tras `operador` = «Guardia A», `nota` y `descartar`, y después recargar: `data-estado=descartado` con operador, nota y hora visibles. | `registrarRevision`, `persistir`, `cargarRegistro`, `consistencia`. |
| AC-016 | `exportar` descarga JSON con `avisos` y `revisiones`; totales y lista sin cambios; sin palabras prohibidas. | `exportarRegistro`, D-55. |

### Ficheros de fase 2

- `vigilante.js` (nuevo): SK-005 y SK-006 puros, umbrales, orden, exportación y coherencia.
- `app.js`: estado `S.vig` y `S.conAviso`, sección «Vigilancia» (`vigilar`, `pintarAvisos`, `revisar`, `seleccionarAviso`, `exportarRegistro`, `iniciarVigilancia`), engarces en `actualizar`, `aplicarInstantanea`, `pintarTrenes`, `instalarTeclado` y `arrancar`.
- `index.html`: sección `panel-avisos` y carga de `vigilante.js`.
- `style.css`: estilos del panel y marca `.con-aviso`.
- `dev-server.js`: `ESCENARIO=vigilancia` (`estadoVigilancia`, `VIG_PASO`).
