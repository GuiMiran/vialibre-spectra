# Rodalies en vivo (capa 14)

**Alcance.** Modo de la app alimentado por los feeds GTFS-RT públicos de Renfe para Rodalies de Catalunya, a través del relé del propietario. Paquete de cambio: `specs/002-rodalies-en-vivo/`. No es un sistema de seguridad ni oficial (constitución III).

## Glosario
| Término | Definición | Evitar |
|---|---|---|
| Relé | Worker que pide los feeds a Renfe y añade CORS y caché de 15 s | Servidor de Renfe |
| Vehículo | Entidad `vehicle` de `/posiciones`; se identifica por `vehicle.vehicle.label` (p. ej. `R2-77620`) | Tren físico |
| Línea | Prefijo de la etiqueta antes del guion (`R2`, `RG1`, `RL4`, `RT2`) | Ruta GTFS |
| Próxima estación | `stopId` del vehículo cuando `currentStatus` es `INCOMING_AT` o `IN_TRANSIT_TO` | Destino final |
| Retraso desconocido | Tren sin `tripUpdate.delay` para su `tripId` | Retraso cero |

## Reglas
- BR-021: Un vehículo es de Rodalies si su línea empieza por `R` (incluye `RG`, `RL`, `RT`) o su `tripId` empieza por `5150J`. Los demás se ignoran.
- BR-022: Posición: si `vehicle.position` existe, `x,y` = proyección Mercator de `base-cat.json` (`proyeccion.escala`, `proyeccion.traslacion`): x = escala·λ + tx, y = ty − escala·ln(tan(π/4 + φ/2)), con λ y φ en radianes. Sin posición, el vehículo suma a `sinPosicion`.
- BR-023: Número `n` = parte de la etiqueta tras el guion (`77620`), como cadena. Producto `p` = 30 («Rodalies»). Línea `lin` = prefijo. Color de línea desde `base-cat.json`.
- BR-024 (ampliada por la capa 15: sin `delay`, el retraso se estima con el horario del día, BR-034): `ret` = redondeo de `delay`/60 del `tripUpdate` con el mismo `tripId`. Si falta, `retDesconocido: true` y `ret` ausente: nivel `desconocido`, texto «sin dato de retraso», fuera de la lista de llegadas, del total de retrasos y del indicador central; sí cuenta en el total del mapa.
- BR-025: Velocidad: con una observación anterior del mismo vehículo cuyo `timestamp` difiera entre 5 y 180 s, `vx`,`vy` = desplazamiento en el plano / segundos y `kmh` = distancia en km (plano / `escalaKm`) / horas. Si supera 200 km/h, se descarta y `kmh` queda ausente («calculando…»). Con `STOPPED_AT`, `kmh` = 0 y sin `vx`,`vy`.
- BR-026: `ts` = `vehicle.timestamp`·1000. `fuentes.renfe.hora` = `flotaHora` = ISO de `header.timestamp`; `fuentes.renfe.ok` = respuesta 200 de `/posiciones`. `generado` = reloj del navegador (desfase 0).
- BR-027: Estaciones (`est`) desde `base-cat.json` con su provincia del IGN. `ant` y `sig` = `stopId` actual si `STOPPED_AT`; si no, `sig` = `stopId` y `ant` ausente. `stopId` `00000` o desconocido: sin `sig`. `hs` = HH:MM en Europe/Madrid de `stopTimeUpdate[0].arrival.time` si su `stopId` coincide con `sig`. `des` y `lleg` se omiten: el feed no garantiza el destino final.
- BR-028: Cabecera en modo Rodalies: «En vivo · Renfe Rodalies, datos de las HH:MM» o «Renfe no responde. Últimos datos de las HH:MM» (mismo criterio de 180 s que BR-005). Un 502 o fallo del relé aplica BR-005 (aviso de conexión y se conservan los datos previos).
- BR-029: El filtro de producto `rod` y el nivel `desconocido` solo existen en el modo Rodalies (activado por `VIALIBRE_CONFIG.modo = 'rodalies'`). En el modo base, la app se comporta como en las fases 1–2.
- BR-030: Vigilancia en modo Rodalies: «estación cercana» = 0,3 km y salto = 0,15 km/s, convertidos con `escalaKm`. Los umbrales de tiempo (300 s y 600 s) y de velocidad (4 km/h) no cambian.
- BR-031: Atribución visible en todo momento: «Datos: Renfe (CC BY 4.0) · Límites: © IGN (CC BY 4.0) · App no oficial · Referencia: Vía libre, de Álvaro Hernández».

## Contratos
### OP-006: Leer feeds — `GET {relé}/posiciones` y `GET {relé}/retrasos`
PRE · Turno de actualización (BR-005). POST · GTFS-RT en JSON: `header.timestamp` (s), `entity[].vehicle{trip.tripId, position{latitude, longitude}?, currentStatus, timestamp, stopId, vehicle{id, label}}` y `entity[].tripUpdate{trip.tripId, delay?, stopTimeUpdate[{stopId, arrival{time, delay}}]}`. ERROR · Si `/retrasos` falla y `/posiciones` no, todos los trenes llevan `retDesconocido`.
### OP-007: Adaptar — función pura `adaptar(posiciones, retrasos, estatico, anterior, ahoraMs)`
POST · `{estado, memoria}`: `estado` cumple OP-003 ampliado (`lin`, `retDesconocido`); `memoria` guarda la última observación por vehículo para BR-025.

## Invariantes
- INV-010: Ningún tren de la lista de llegadas tiene `retDesconocido`.
- INV-011: El adaptador no inventa posiciones, retrasos ni destinos: todo campo sale del feed, del GTFS estático o de una regla de esta capa.
- INV-012: La atribución de BR-031 está presente en el DOM en todo momento en modo Rodalies.

## Criterios
Definidos en `specs/002-rodalies-en-vivo/spec.md` (AC-017..AC-023), con los textos y selectores de esta capa y de `ensayo/HARNESS.md`.
