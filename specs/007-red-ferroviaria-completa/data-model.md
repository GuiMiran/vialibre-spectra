# Data Model: Red ferroviaria completa

## Entidad: FuenteRed

- `nombre`: nombre y proveedor.
- `licencia`: texto de licencia compatible.
- `fecha`: fecha de extracción o revisión.
- `version`: identificador estable usado por `/api/red`.
- `estado`: disponible, incompleta o caída.

## Entidad: Estacion

- `codigo`: identificador usado por el contrato.
- `nombre`: denominación visible.
- `provincia`: provincia normalizada.
- `proyeccion`: coordenadas `x`, `y` dentro del plano SVG.

## Entidad: SegmentoRed

- `origen`: estación o punto geográfico válido.
- `destino`: estación o punto geográfico válido.
- `puntos`: secuencia compacta `[x1, y1, x2, y2]` o trayectoria ampliada.
- `tipo`: AV, LD, MD, regional u otro cuando exista.

## Entidad: RedFerroviaria

- `version`: coincide con la instantánea que la activa.
- `segmentos`: colección completa de segmentos validados.
- `estaciones`: índice por código.
- `fuente`: metadatos de procedencia.

## Relaciones

- Una red contiene estaciones y segmentos.
- Un segmento une dos puntos de la red.
- Un marcador de tren se proyecta sobre el segmento más cercano válido.
- Una instantánea puede activar una versión específica de red.

## Reglas de validez

- Cada segmento tiene cuatro coordenadas numéricas finitas.
- Ningún segmento debe quedar fuera del plano visible.
- No se aceptan datos sin metadatos de procedencia.
- La red anterior se conserva si una nueva versión falla su validación.
