# Contract: `/api/red`

## Request

`GET /api/red?v=<version>`

## Response

`200 application/json`

```json
[
  [394.7, 337.4, 378.6, 467.3]
]
```

Cada elemento es un segmento ferroviario `[x1, y1, x2, y2]`.

## Compatibility

- Mantener una matriz de cuatro números por segmento.
- Mantener `red` en `/api/estado` como selector de versión.
- Fallar una carga inválida sin sustituir la red anterior.
- Mantener la geometría de la versión anterior durante el reintento.

## Validation

- Array JSON válido.
- Al menos 252 segmentos para esta versión objetivo.
- Todos los valores numéricos y finitos.
- Ningún segmento fuera del plano dibujable.
- Toda coordenada visible corresponde a un punto de red conocido o interpolado desde estaciones.
