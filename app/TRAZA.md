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

## Fase 3 — Rodalies en vivo (14-rodalies.md, specs/002-rodalies-en-vivo)

`adaptador.js` = `app/rodalies/adaptador.js`. Pruebas propias del constructor (desechables, fuera del repo): unitarias en Node del adaptador y Playwright sobre `rodalies/index.html` con GTFS-RT sintético. No sustituyen a la batería independiente (T008).

| Regla / requisito | Implementación |
|---|---|
| BR-021 · FR-006 | `adaptador.js`: `esRodalies`, `partesEtiqueta`; los demás vehículos se ignoran en `adaptar`. |
| BR-022 · FR-007 | `adaptador.js`: `proyectar` (Mercator con `proyeccion.escala` y `traslacion`); sin posición → `sinPosicion` (DUDAS F3-11, F3-19). |
| BR-023 | `adaptador.js`: `n` tras el guion, `p = 30`, `lin`, `color`; `app.js`: `TIPOS` con `rod` en modo Rodalies, `NOMBRE_PROD[30]`, `data-linea` en `pintarTrenes`; colores en `pintarRed` (`CFG.coloresRed`) y en la ficha (`CFG.coloresLinea`). |
| BR-024 · FR-008 | `adaptador.js`: `ret` = `round(delay/60)` por `tripId`, si no `retDesconocido`; `app.js`: `sinRet`, `nivelTren` (`desconocido`), `durTren` («sin dato de retraso»), `filasLlegadas` y `totales` los excluyen; gris en `rodalies.css`. |
| BR-025 · FR-009 | `adaptador.js`: memoria `{ult, ant, visto}` por etiqueta, ventana 5–180 s, descarte > 200 km/h, `STOPPED_AT` → `kmh = 0` sin `vx`, `vy` (DUDAS F3-03, F3-04, F3-09). |
| BR-026 · FR-010 | `adaptador.js`: `ts` = `vehicle.timestamp`·1000; `fuentes.renfe.hora` = `flotaHora` = ISO de `header.timestamp`; `generado` = `ahoraMs`. |
| BR-027 · FR-011 | `adaptador.js`: `est` desde `base-cat.json`, `sig`/`ant` según `currentStatus`, `00000` o desconocido sin `sig`, `hs` con `hhmmMadrid` si coincide la parada; sin `des` ni `lleg`. `app.js`: `fichaRodalies` (`ficha-linea`, `ficha-proxima`, `ficha-velocidad`), filas de lista en modo Rodalies. |
| BR-028 · FR-014 | `adaptador.js`: textos `textoVivo`/`textoAntiguo` en `VIALIBRE_CONFIG`, `rele` configurable, `estadoVivo` → 502 si fallan `/posiciones` o la base; `app.js`: `txtCfg` en `pintarCabecera`. BR-005 sin cambios (`actualizar`). |
| BR-029 | `app.js`: `CFG`, `RODALIES`; cada gancho comprueba el modo o la presencia de configuración. Sin `VIALIBRE_CONFIG`, mismos textos, tipos, prefijo de almacenamiento y ficha (salvo el `data-testid` añadido, F3-18). |
| BR-030 · FR-012 | `app.js`: `umbralesVig` (0,3 km y 0,15 km/s × `escalaKm`), `pintarUmbrales`, `distTxt`; `vigilante.js`: `explicar` en km si los umbrales traen `escalaKm`, `exportar(registro, ahora, umbrales)`. |
| BR-031 · FR-013 | `rodalies/index.html`: `[data-testid=atribucion]` en barra fija inferior; aviso inicial y pie con «no oficial» y «no es un sistema de seguridad»; sin `banda-simulacion`. |
| OP-006 | `adaptador.js`: `leerRele('/posiciones')`, `leerRele('/retrasos')` (este último tolera fallo → `null`). |
| OP-007 | `adaptador.js`: `adaptar(posiciones, retrasos, estatico, anterior, ahoraMs)` pura → `{estado, memoria}`; `module.exports` y `window.AdaptadorRodalies`. `base` y `red` para OP-001/OP-002. |
| INV-010 | `app.js`: `filasLlegadas` filtra `!sinRet(t)`. |
| INV-011 | `adaptador.js`: cada campo sale del feed (`n`, `lin`, `x`, `y`, `ts`, `ret`, `sig`, `ant`, `hs`, `kmh` estimada por BR-025) o de `base-cat.json` (`est`, `color`); no se emiten `des`, `ori` ni `lleg`. |
| INV-012 | `rodalies/index.html`: atribución estática en el DOM, sin `hidden`, `position: sticky` y `z-index` sobre el velo (`rodalies.css`). |

### Criterios de aceptación de fase 3 (observables con HARNESS.md)

| AC | Cómo se observa | Implementación |
|---|---|---|
| AC-017 | Un `marcador[data-linea=R1]`, el R4 en «1 tren sin posición», ningún C4. | `esRodalies`, `proyectar`, `sinPosicion`. |
| AC-018 | `data-nivel=grave`, fila `+26 min`; el otro `data-nivel=desconocido`, ficha «sin dato de retraso», fuera de `total-retrasos` y `mediana`. | `adaptar`, `nivelTren`, `durTren`, `totales`, `filasLlegadas`. |
| AC-019 | `ficha-velocidad` «72 km/h» con dos lecturas a 20 s y 0,40 km; «calculando…» con una. | BR-025 en `adaptar`; `objetivo` extrapola con `vx`, `vy`. |
| AC-020 | Cabecera «Renfe no responde…» con 181 s; 502 → `aviso-conexion` y marcadores conservados. | `frescura` (sin cambios), `estadoVivo`. |
| AC-021 | `atribucion` visible con los tres textos; sin `banda-simulacion`. | `rodalies/index.html`. |
| AC-022 | `ficha-linea` «R2», `ficha-proxima` «Estación · HH:MM». | `fichaRodalies`, `hhmmMadrid`. |
| AC-023 | AC-001..AC-016 en `app/` (modo base). | BR-029; regresión `ensayo/evaluator2`. |

### Ficheros de fase 3

- `rodalies/adaptador.js` (nuevo): OP-007 puro, `base`, `red`, configuración por defecto e intercepción de `fetch`.
- `rodalies/index.html` (nuevo), `rodalies/rodalies.css` (nuevo), `rodalies/pagina.js` (nuevo, solo presentación: leyenda de líneas y etiquetas al acercar).
- `app.js`: `CFG`/`RODALIES`, `TIPOS` y prefijo de almacenamiento en modo Rodalies, `sinRet`/`nivelTren`/`durTren`, `filasLlegadas`, `totales`, `pintarCabecera`, `pintarRed`, `pintarTrenes`, `pintarFicha` + `fichaRodalies`, `pintarLista`, `umbralesVig`, `distTxt`, `pintarUmbrales`, `exportarRegistro`.
- `vigilante.js`: `km`, `dist` en `explicar`; tercer parámetro opcional de `exportar`.

## Paquete 010 — Retraso estimado con el horario del día (15-horario.md)

| Requisito / regla | Implementación |
|---|---|
| FR-039 · BR-032 (generación) | Fuera de `app/`: `ensayo/scripts/horario-rodalies.mjs` y `.github/workflows/horario.yml` (T002–T003, orquestador). La app solo consume el formato `{fecha, generado, fuente, viajes}`. |
| FR-040 · BR-032 (lectura) | `rodalies/adaptador.js`: `HORARIO_URL`, `CFG.horario` por defecto, `pedirHorario` con caché de 1 h (`HORARIO_TTL_MS`), reintento cada 5 min (`HORARIO_REINTENTO_MS`), petición al cargar y espera máxima de 1 s en `estadoVivo` (`HORARIO_GRACIA_MS`); un fallo no afecta a `/api/estado` (DUDAS P10-02, P10-03). |
| FR-041 · BR-034 | `rodalies/adaptador.js`: `retrasoEstimado` (redondeo de (`arrival.time` − (medianoche + programada)) / 60 con `stopTimeUpdate[0]`), `medianocheMadrid` + `desfaseMadrid` (desfase real con `Intl` para esa fecha), `t.retEstimado = true`. |
| FR-042 · BR-035 | `rodalies/adaptador.js`: en `adaptar`, `tripUpdate.delay` se evalúa antes y la estimación solo se calcula si falta. |
| FR-043 · BR-033 | `rodalies/adaptador.js`: `horarioValido` (fecha = `fechaMadrid(ahoraMs)`), sin horario, viaje, parada u hora → `retDesconocido`. |
| FR-044 · BR-036 | `rodalies/adaptador.js`: `numeroTren(tripId, etiqueta)` (DUDAS P10-07). |
| FR-045 · BR-037 | `app.js`: `fichaRodalies` → fila «Fuente del retraso» `[data-testid=ficha-retraso-fuente]` («estimado con el horario oficial» / «publicado por Renfe», oculta sin dato); `pintarTrenes` → `data-ret-estimado="true"`; `pintarHorarioDia` (desde `pintarCabecera`, solo modo Rodalies) → `[data-testid=horario-dia]` «Horario del AAAA-MM-DD» / «Horario del día no disponible» y `data-horario`. `rodalies/index.html`: elemento `horario-dia` bajo la cabecera. `rodalies/rodalies.css`: estilos `.horario-dia`, `.fd-fuente`. |
| BR-033 (estado) | `rodalies/adaptador.js`: `estado.horarioFecha` y `estado.horarioValido` (DUDAS P10-09). |
| INV-013 | `adaptar` solo calcula `medianoche` y estimaciones si `horarioValido(horario, ahora)`; el horario de otro día solo se muestra como fecha. |
| INV-014 | `retEstimado` solo se asigna en la rama sin `delay`; la ficha dice «estimado» solo con `retEstimado` y sin `retDesconocido`. |
| OP-007 (firma) | `adaptar(posiciones, retrasos, estatico, anterior, ahoraMs, horario)`: sexto parámetro opcional; sin él, mismo resultado que antes salvo `n` (BR-036) y los dos campos nuevos del estado. |
| BR-029 | Ningún cambio de comportamiento en el modo base: `pintarHorarioDia` y `data-ret-estimado` dependen de `RODALIES`; `horario-dia` solo existe en `rodalies/index.html`. |

### Comprobaciones del constructor (orientativas, no cuentan como evidencia)
- Pruebas unitarias desechables en Node de `adaptar` con GTFS-RT y horario sintéticos: AC-031 (+18, estimado), AC-032 (`delay` 300 → +5, sin estimado), AC-033 (sin horario, otra fecha, sin viaje, sin parada), AC-034 (−90 s → −1), AC-035 (`77528`), medianoche en días de cambio de hora.
- Regresión de caja negra: `ensayo/evaluator3` pasa=23, `ensayo/evaluator4` pasa=3.
- Playwright con relé y horario interceptados: ficha con «estimado con el horario oficial», marcador `data-ret-estimado="true"`, «Horario del AAAA-MM-DD», sin errores de consola con horario válido.

## Change 011 — unificación Vercel
- FR-048 / BR-040: `totales()` muestra «—» en Rodalies si ningún retraso es conocido, sin tocar los cálculos del modo base.
- FR-046 / BR-038: `scripts/build-preview.mjs` empaqueta ruta `/rodalies/`, el adaptador de Rodalies y la vista nacional recuperada; `config-vercel.js` apuntará al proxy same-origin. El adaptador incorpora los cambios del paquete `011-retraso-incoherente`. Evidencia y límites en `specs/011-unificacion-vercel/evidence.md`.

## Paquete 011 — Retrasos incoherentes (15-horario.md)

| Requisito / regla | Implementación |
|---|---|
| Constantes | `rodalies/adaptador.js`: tabla única `COHERENCIA` = { `margenFinViajeMin`: 120, `retrasoMaxMin`: 240, `adelantoMaxMin`: −30 }, exportada en la API de Node. |
| FR-046 · BR-038 | `rodalies/adaptador.js`: `estimar(tu, horario, medianoche)` → `{min, incoherente}` con la última llegada programada del viaje (máximo de sus paradas, DUDAS P11-01); `retrasoEstimado` la envuelve y conserva su resultado. |
| FR-047 · BR-039 | `rodalies/adaptador.js`: `fueraDeTope(min)`, aplicado en `adaptar` al `delay` publicado y al estimado (DUDAS P11-02, P11-03). |
| FR-048 · INV-015 | `rodalies/adaptador.js` (`adaptar`): `t.retIncoherente = true` sin `ret`. `app.js`: `incoherente(t)` y `sinRet(t)` incluye `retIncoherente`, así quedan fuera `filasLlegadas`, `totales` (`total-retrasos`, `mediana`) y el nivel es `desconocido` (DUDAS P11-04). |
| FR-049 · BR-039 | `app.js`: `durTren` → «dato incoherente del feed» (ficha y `aria-label`); `pintarTrenes` → `data-ret-incoherente="true"` y recuento; `pintarIncoherentes(n)` → `[data-testid=incoherentes]` «N con dato incoherente», `hidden` si N = 0. `rodalies/index.html`: elemento `incoherentes` junto a `horario-dia`. `rodalies/rodalies.css`: `.incoherentes`. |
| BR-029 | Sin cambios en el modo base: todo depende de `RODALIES`; `incoherentes` solo existe en `rodalies/index.html`. |

### Comprobaciones del constructor (orientativas, no cuentan como evidencia)
- Pruebas unitarias desechables en Node: AC-037 (viaje 06:52–08:11, llegada 14:13 → `retIncoherente`, sin `ret`), AC-038 (+100 coherente, estimado), AC-039 (estimado +241, publicado +241 y −31 incoherentes; +240 y −30 coherentes), bordes de +120 min exactos y +1 s, sin horario sigue `retDesconocido`.
- Regresión de caja negra: `ensayo/evaluator5` pasa=32, falla=0, sin_evidencia=4.
- Playwright con relé y horario interceptados: marcadores incoherentes en `desconocido` con `data-ret-incoherente="true"`, «2 con dato incoherente», lista y `total-retrasos` sin ellos, ficha «dato incoherente del feed»; con N = 0 el contador queda oculto; sin errores de consola.


### Unificación Vercel — T007, aclaración de revisión (capa 16)
- FR-048 / BR-040 / AC-038: `deployment/live/lib/renfe.js::normalize` resuelve parada y actualización exacta, mantiene prioridad del retraso de viaje; `renfe.test.js`.
- FR-046 / BR-038 / AC-037: `deployment/live/public/app.js::pintarTrenes`, evento teclado SVG y grupo accesible de `index.html`; foco visible en `style.css`.
- FR-046 / BR-038 / AC-038: `deployment/live/public/rules.js::createBaseLoader` y `app.js::cargarBase`, `actualizar`; `rules.test.js` asegura reintento/deduplicación. Evidencia constructor en el paquete de unificación.

## Paquete 014 — Interfaz común (16-release.md)
- FR-060 · BR-045: `comun.css` (selector, estado, línea de aviso, leyenda, plegables, atribución). `rodalies/rodalies.css` y `deployment/live/public/style.css` solo tienen lo propio de cada red.
- FR-061: `nav.redes` en las dos páginas; `scripts/build-preview.mjs` cambia el enlace a la vista de ensayo por `/espana/`.
- FR-062 · BR-047: `app.js::avisoInicial` no hace nada si la página no tiene `aviso-inicial`; `index.html` (ensayo) lo conserva.
- FR-063 · BR-046/BR-048: `deployment/live/public/app.js::pintarCabecera`, `pintarTipos`, `pintarTrenes`, `pintarFicha`, `pintarLista`.
- AC-059: `rodalies/index.html`, `details.vig-detalle`; contador, límites y mensajes quedan fuera.

## Paquete 015 — URL canónica (changelog)
- FR-065 / AC-060: `README.md` distingue producción, referencia original y evaluación.
- FR-066 / AC-061: `index.html`, `rodalies/index.html` y `style.css` etiquetan las vistas históricas y enlazan producción sin redirección.
- FR-067 / AC-062: `scripts/build-preview.mjs` excluye el aviso de Rodalies de producción; `test/url-canonica.test.mjs` comprueba ambas fuentes y el build.
- FR-068: `specs/015-url-canonica/evidence.md` registra comprobaciones y límites. Las cifras de `landing/` se actualizan por el nuevo paquete y sus criterios.
