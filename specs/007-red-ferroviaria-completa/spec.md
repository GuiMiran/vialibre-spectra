# Feature Specification: Red ferroviaria completa

**Feature Branch**: `feature/red-ferroviaria-completa`

**Created**: 2026-12-18

**Status**: Draft

**Input**: Ampliar el mapa para que muestre una red ferroviaria comparable a la referencia visual de Vía libre de Álvaro, con muchos más trazados que los 84 segmentos actuales y sin trenes fuera de vía.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Consultar la red ferroviaria real (Priority: P1)

Como usuaria quiero ver el mapa con una red ferroviaria española amplia y reconocible, con conexiones entre muchas estaciones, en lugar de solo 27 corredores principales con segmentos rectos.

**Why this priority**: Es el propósito central de la mejora visual y la diferencia principal respecto a la referencia.

**Independent Test**: Abrir el mapa y comparar la presencia de líneas: debe haber varias conexiones adicionales en Galicia, Castilla, Andalucía, Levante y Cataluña.

**Acceptance Scenarios**:

1. **Given** el mapa cargado, **When** se pinta la base ferroviaria, **Then** la red contiene más trazados que el conjunto actual de 84 segmentos.
2. **Given** una estación que pertenece a la red, **When** se dibuja el mapa, **Then** aparece unida por trazados continuos a sus vecinos ferroviarios cercanos.
3. **Given** la red cargada, **When** se redimensiona o desplaza el mapa, **Then** las líneas mantienen su posición relativa y legibilidad.

### User Story 2 - Mantener trenes sobre vías (Priority: P1)

Como usuaria quiero que las posiciones sintéticas o públicas sigan los trazados reales y nunca aparezcan aisladas en medio de tierra o mar.

**Why this priority**: Evita representar una posición de tren de forma incorrecta o engañosa.

**Independent Test**: Inspeccionar todos los marcadores visibles y comprobar que cada uno coincide con un segmento de la red dentro de una tolerancia visual pequeña.

**Acceptance Scenarios**:

1. **Given** una posición publicada o extrapolada, **When** se calcula su punto efectivo, **Then** se proyecta sobre el tramo ferroviario más cercano válido.
2. **Given** una posición no resoluble sobre la red, **When** se intenta pintar, **Then** el marcador no aparece hasta que exista una posición compatible.
3. **Given** el mapa estático ampliado, **When** se cambia el filtro de trenes, **Then** los trazados no desaparecen ni se reinterpretan.

### User Story 3 - Diferenciar calidad de datos (Priority: P2)

Como usuaria quiero saber si la red visible procede de una fuente ferroviaria disponible o de una reconstrucción simplificada.

**Why this priority**: La constitución exige honestidad sobre los límites y atribución visible.

**Independent Test**: Revisar la interfaz y la atribución sin ocultar la procedencia de la red.

**Acceptance Scenarios**:

1. **Given** una red procedente de datos abiertos, **When** se muestra, **Then** la fuente y licencia están visibles o registradas.
2. **Given** un trazado simplificado, **When** se muestra, **Then** no se presenta como recorrido físico exacto.

### Edge Cases

- La fuente ferroviaria puede estar ausente o incompleta: la app debe conservar la última red válida si existe.
- Puede haber estaciones con coordenadas válidas pero sin relación en la fuente: deben mostrarse con trazados posibles solo si hay evidencia suficiente.
- Una posición puede quedar fuera de la red después de extrapolar: debe ocultarse o ajustarse al tramo válido sin inventar velocidad.
- Líneas duplicadas, vías paralelas o trayectos opuestos deben dibujarse sin saturar el mapa.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-028**: El sistema MUST ampliar la red ferroviaria visible respecto a la cobertura actual y mantener sus trazados separados de las estaciones y marcadores.
- **FR-029**: El sistema MUST conservar todos los trazados válidos al cambiar filtros de tren, zona o lista.
- **FR-030**: Cada marcador visible MUST estar asociado al segmento ferroviario más cercano dentro de la red cargada.
- **FR-031**: La aplicación MUST indicar que los trazados son orientativos cuando no sean geometría física exacta.
- **FR-032**: La red MUST conservarse durante fallos de posiciones sin apagar la cartografía ferroviaria.
- **FR-033**: El sistema MUST declarar la procedencia y licencia de la fuente usada para ampliar la red.
- **FR-034**: El sistema MUST probar automáticamente el número mínimo de segmentos, la ausencia de marcadores fuera de la red y la persistencia de la red al cambiar filtros.
- **FR-035**: La fuente de red efectiva MUST usar preferentemente el GTFS oficial de Renfe cuando esté disponible y validado; si falta cobertura, se deberá usar una fuente abierta documentada antes de completar el trazado manual.

### Key Entities

- **Red ferroviaria**: colección de trazados, estaciones y relaciones utilizadas para dibujar el mapa.
- **Segmento**: dos puntos geográficos conectados que representan una parte orientativa de una vía o corredor.
- **Estación**: entidad con nombre, provincia y coordenadas proyectadas.
- **Marcador de tren**: posición publicada o extrapolada que debe resolverse sobre la red.
- **Fuente de red**: proveedor, licencia, versión y fecha de la geometría ferroviaria.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: La red visible contiene al menos 252 segmentos dibujados, triplicando la cobertura actual de 84.
- **SC-002**: El 100% de los marcadores visibles coinciden con un segmento de la red dentro de una tolerancia visual de 2 unidades del plano.
- **SC-003**: En una revisión visual de escritorio, al menos Galicia, Asturias, Castilla y León, Castilla-La Mancha, Andalucía, Levante y Cataluña muestran trazados identificables.
- **SC-004**: Cambiar filtros no elimina ni modifica ningún trazado de la red.
- **SC-005**: La interfaz informa claramente de que la geometría es orientativa o identifica la fuente exacta.

## Assumptions

- Se mantiene la arquitectura HTML/CSS/JavaScript SVG sin build ni dependencias nuevas en tiempo de ejecución.
- Se conserva el contrato `/api/base`, `/api/red` y `/api/estado`.
- Los trazados nuevos deben tener licencia compatible y atribución visible.
- La red actual de 84 segmentos se considera cobertura mínima insuficiente.
- La geometría física exacta puede quedar fuera del alcance si la fuente no aporta trazados finos.

## Out of Scope

- Navegación paso a paso o cálculo de itinerarios.
- Integración de fuentes privadas o credenciales externas.
- Predicción de la ocupación física de vías.
- Sustitución de sistemas oficiales de circulación ferroviaria.
