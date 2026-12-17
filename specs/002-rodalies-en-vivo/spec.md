# Especificación: Rodalies en vivo

**Paquete**: `002-rodalies-en-vivo` · **Creado**: 2026-12-17 · **Estado**: Borrador para revisión
**Entrada**: «Rodalies en vivo: adaptar los feeds GTFS-RT públicos de Renfe al contrato de la app, con mapa de Cataluña y atribución».
**Capas afectadas**: `.spectra/14-rodalies.md` (nueva); BR-002, BR-004, BR-006 y OP-003 (ampliación compatible); BR-012/BR-014 (umbrales en km). Todo lo demás de 00–13 se conserva.

## Contexto
Renfe publica en abierto, con licencia CC BY 4.0, las posiciones y retrasos de Cercanías y Rodalies en GTFS-RT (`gtfsrt.renfe.com`). El navegador no puede leerlos desde otro dominio porque no envían CORS, así que se leen a través del relé del propietario (`vialibre-rele.guidomirandamercado.workers.dev`: `/posiciones`, `/retrasos`), que solo añade CORS para `guimiran.github.io` y una caché de 15 s. La app de las fases 1–2 consume el contrato `/api/base`, `/api/red`, `/api/estado`; esta fase añade un **adaptador en el navegador** que construye ese contrato a partir de los feeds, sin cambiar el núcleo de la app más de lo imprescindible.

## Historias
- **US-009 (Must)**: Como viajero de Rodalies quiero ver en un mapa de Cataluña dónde están ahora los trenes y cuánto retraso llevan, con datos reales y su antigüedad.
- **US-010 (Must)**: Como viajero quiero saber la línea de cada tren, su próxima estación y la hora prevista de llegada a ella.
- **US-011 (Must)**: Como usuario quiero saber de dónde salen los datos y que la app no es oficial.
- **US-012 (Should)**: Como operador de guardia quiero que el vigilante de la capa 13 funcione con datos reales y umbrales con sentido en distancias de Rodalies.

## Escenarios de aceptación
- **AC-017 · Posiciones**: Dado un feed con un tren R1 con posición, un R4 sin posición y un C4 (no Rodalies), cuando se procesa, entonces hay un único marcador (el R1) en la proyección de su latitud y longitud, el R4 cuenta como «sin posición» y el C4 no aparece.
- **AC-018 · Retrasos**: Dado un tren con `delay` 1560 s y otro sin dato de retraso, cuando se pinta, entonces el primero muestra +26 min en nivel grave y aparece en llegadas con retraso; el segundo se dibuja en nivel `desconocido`, con el texto «sin dato de retraso», y no cuenta en la lista ni en el total de retrasos ni en el indicador central.
- **AC-019 · Velocidad estimada**: Dadas dos observaciones del mismo vehículo separadas 20 s y 0,40 km, cuando llega la segunda, entonces la ficha muestra 72 km/h (±5) y el marcador extrapola en la misma dirección; con una sola observación muestra «calculando…».
- **AC-020 · Frescura y caídas**: Dado `header.timestamp` con 181 s de antigüedad respecto al reloj del navegador, entonces la cabecera muestra datos antiguos; dado un 502 del relé, entonces aparece el aviso de conexión y se conservan las posiciones previas.
- **AC-021 · Atribución y modo**: La página muestra de forma visible «Datos: Renfe (CC BY 4.0)», «no oficial» y la referencia a Vía libre de Álvaro Hernández, y no muestra la banda de simulación.
- **AC-022 · Línea y próxima estación**: Al seleccionar un tren R2, la ficha muestra «R2», el nombre de la próxima estación según el GTFS estático y la hora prevista de llegada a ella en HH:MM peninsular.
- **AC-023 · Regresión**: AC-001..AC-016 siguen pasando con la app base.

## Requisitos funcionales
- **FR-006**: Solo se representan vehículos de Rodalies, identificados por la etiqueta de línea (`R…`, `RG…`, `RL…`, `RT…`) o el prefijo de viaje `5150J`.
- **FR-007**: `x`, `y` se calculan con la misma proyección que genera la base cartográfica de Cataluña; las estaciones, líneas y provincias salen de un extracto estático del GTFS de Cercanías de Renfe y de los límites del IGN.
- **FR-008**: `ret` = `tripUpdate.delay` / 60 redondeado; sin dato, el tren lleva `retDesconocido` y se trata como en AC-018.
- **FR-009**: La velocidad y `vx`, `vy` se estiman a partir de dos observaciones del mismo vehículo con `timestamp` distinto y separadas entre 5 y 180 s; por encima de 200 km/h la estimación se descarta.
- **FR-010**: `ts` = `vehicle.timestamp`; `fuentes.renfe.hora` y `flotaHora` = `header.timestamp`; `generado` = reloj del navegador.
- **FR-011**: La ficha muestra línea, próxima estación (`stopId`) y su hora prevista (`stopTimeUpdate.arrival.time`). Con `STOPPED_AT`, la estación actual es anterior y siguiente a la vez.
- **FR-012**: Los umbrales de distancia del vigilante se expresan en km (estación cercana 0,3 km, salto 0,15 km/s) y se convierten a unidades del plano con la escala de la proyección.
- **FR-013**: Atribución visible: Renfe (CC BY 4.0), IGN para los límites, Natural Earth si se usa, y «no oficial».
- **FR-014**: La URL del relé es configurable; si falla, se aplica BR-005 sin datos inventados.

## Criterios de éxito
- **SC-004**: AC-017..AC-023 pasan en una evaluación independiente de caja negra en CI.
- **SC-005**: La página publicada en `guimiran.github.io` muestra trenes reales de Rodalies con antigüedad menor de 3 minutos en una comprobación manual registrada.
- **SC-006**: La batería nueva detecta al menos un mutante por criterio crítico (AC-017, AC-018, AC-020).

## Fuera de alcance
Otros núcleos de Cercanías, avisos de servicio (`/avisos`), horarios completos, rutas a pie y cualquier uso como sistema de seguridad o predicción de incidencias.

## Supuestos y dudas abiertas
- El `tripId` del tiempo real no coincide siempre con el GTFS estático, así que no se garantiza el destino final: `des` puede faltar y entonces el tren solo aparece con la zona «Toda España». Pendiente de confirmar con datos.
- `currentStatus` puede venir sin `stopId` válido (`00000`): la próxima estación queda vacía.
