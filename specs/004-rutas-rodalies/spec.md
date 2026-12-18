# Especificación: selector de rutas Rodalies

**Paquete**: `004-rutas-rodalies` · **Creado**: 2026-12-18 · **Estado**: Aprobado para implementación

## Historia

- **US-014**: Como viajero quiero pulsar una línea de Rodalies para identificar claramente su recorrido completo en el mapa.

## Requisitos

- **FR-018**: Todas las líneas presentes en la cartografía estática se muestran como botones accesibles con su nombre y color.
- **FR-019**: Al activar una línea, su geometría completa se dibuja resaltada en la capa de ruta y el botón comunica el estado seleccionado.
- **FR-020**: Pulsar de nuevo la línea activa, pulsar Escape o seleccionar otra línea limpia o sustituye el resaltado sin modificar los datos de trenes.

## Aceptación

- **AC-028**: La leyenda contiene un botón por cada línea de `base-cat.json`.
- **AC-029**: Pulsar R1 añade a `#capa-ruta` su trazado, marca el botón con `aria-pressed=true` y no oculta los trenes.
- **AC-030**: Pulsar R1 de nuevo vacía `#capa-ruta`; pulsar R2 sustituye el trazado anterior.

## Fuera de alcance

Calcular itinerarios entre estaciones, modificar el feed en vivo o convertir la selección de línea en filtro de trenes.
