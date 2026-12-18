# Quickstart: validar red ferroviaria completa

## Start

Levantar la aplicación local:

```powershell
$env:PORT=4173
node app/dev-server.js
```

## API validation

```powershell
Invoke-RestMethod http://localhost:4173/api/base
Invoke-RestMethod http://localhost:4173/api/red
Invoke-RestMethod http://localhost:4173/api/estado
```

## Expected

- `/api/base` devuelve la cartografía y estaciones.
- `/api/red` devuelve al menos 252 segmentos válidos.
- `/api/estado` devuelve trenes, estaciones y la versión activa de red.
- Cambiar el filtro de productos no elimina ningún segmento.

## Browser validation

Abrir `http://localhost:4173` y comprobar:

- Trazados visibles en Galicia, Asturias, norte, Levante, Cataluña, Andalucía y Castilla.
- Ningún tren aislado fuera de un segmento.
- Ningún tren fuera del contorno terrestre.
- Mapa legible a tamaño de escritorio y móvil.

## Exit criteria

- 100% de marcadores visibles asociados a un segmento dentro de una tolerancia de 2 unidades.
- Ninguna línea inválida o fuera del plano.
- Fuente y licencia visibles en la atribución.
