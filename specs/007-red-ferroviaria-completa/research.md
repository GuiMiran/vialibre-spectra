# Phase 0 Research: Red ferroviaria completa

## Decision 1: Fuente principal

**Decision**: GTFS oficial de Renfe para AV/LD/MD como fuente principal.

**Rationale**: El proyecto ya utiliza datos Renfe con CC BY 4.0 y el contrato existente ya expresa estaciones y recorridos. Un GTFS aporta relaciones entre estaciones y permite generar segmentos consistentes con los horarios.

**Alternatives considered**:

- OpenStreetMap: cobertura amplia, pero no expresa necesariamente horarios ni servicios Renfe y requiere selección/licencia adicional.
- Base manual actual: suficiente para una demostración limitada, insuficiente para la cobertura solicitada.

## Decision 2: Modelo de trazado

**Decision**: Mantener una geometría estática versionada de red y conservar el contrato JSON existente `/api/red` como lista de segmentos.

**Rationale**: Evita cambiar el frontend y permite evolucionar el origen sin modificar el consumidor. El build puede convertir GTFS en segmentos indexados por versión.

**Alternatives considered**:

- GeoJSON directo: enriquecedor, pero introduciría una forma nueva sin necesidad para el visor actual.
- SVG precompilado: difícil de validar contra estaciones y posiciones.

## Decision 3: Cobertura y validación

**Decision**: El resultado mínimo debe superar los 84 segmentos actuales y pasar la comprobación de marcadores asociados a la red.

**Rationale**: El límite actual es medible y el problema principal es la cobertura. El plan exige una prueba basada en datos reservados y una revisión visual por regiones.

**Unresolved during research**: disponibilidad local del GTFS AV/LD/MD. El plan debe comprobarlo antes de asumir que contiene geometría espacial suficiente.
