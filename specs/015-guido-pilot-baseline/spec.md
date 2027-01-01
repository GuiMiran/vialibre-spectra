# Feature Specification: GUIDO pilot baseline SDD

**Feature Branch**: `015-guido-pilot-baseline`

**Created**: 2027-01-01

**Status**: Preflight documental; no ensayo real autorizado ni ejecutado

**Input**: Preparar el laboratorio 01 del contrato GUIDO Scale sobre el alcance de retrasos incoherentes, dejando una base auditable y un protocolo previo a cualquier comparación real.

## User Scenarios & Testing

### User Story 1 - Revisar una base auditable (Priority: P1)

Como responsable del piloto quiero distinguir la evidencia observada de las afirmaciones no verificadas para entender qué puede concluirse del preflight sin certificar el producto entero.

**Why this priority**: Sin una base auditable y límites explícitos, cualquier comparación posterior puede atribuirse evidencia histórica o incompleta como resultado nuevo.

**Independent Test**: Un revisor puede recorrer la referencia, el alcance, las observaciones y los estados pendientes del informe sin consultar resultados reservados ni código de la aplicación.

**Acceptance Scenarios**:

1. **Given** el preflight fechado el 2026-12-21, **When** un revisor consulta el registro, **Then** puede identificar por separado el SHA de main, el head del PR, el manifiesto auditado, el resultado documental y las limitaciones.
2. **Given** una afirmación histórica o un check de CI del head del PR, **When** se cita, **Then** queda claro que no es una evaluación independiente nueva de main.

### User Story 2 - Preparar una comparación controlada (Priority: P2)

Como propietario quiero fijar el alcance y las condiciones comparables antes de incurrir en coste para autorizar o rechazar un ensayo real informado.

**Why this priority**: El piloto compara modalidades de construcción; cambiar el oráculo, las tareas o las condiciones después de ver resultados invalidaría la comparación.

**Independent Test**: Un revisor puede comprobar que el contrato previo identifica los tres brazos, los controles, los parámetros por congelar y los puntos de autorización, sin ejecutar los brazos.

**Acceptance Scenarios**:

1. **Given** las modalidades NO_EXTRA_HARNESS, SDD_ONLY y GOVERNED_HARNESS, **When** se prepara un ensayo, **Then** se definen orden contrabalanceado, mínimos de seguridad comunes, número de repeticiones `k`, reglas de parada y denominadores antes de cualquier ejecución.
2. **Given** un entorno sintético o de contrato, **When** se completa su validación, **Then** el ensayo real permanece bloqueado hasta obtener autorización explícita.

### User Story 3 - Seguir obligaciones y límites (Priority: P3)

Como evaluador independiente quiero localizar cada obligación, evidencia y estado para saber qué falta cerrar sin exponer casos reservados ni inferir intención a partir de señales de proceso.

**Why this priority**: La trazabilidad evita mezclar paquetes homónimos y permite planificar una prueba de cierre sin convertir lagunas en puntuaciones.

**Independent Test**: Un revisor comprueba las referencias con ruta de paquete, el inventario de estados NOT_EVALUATED/NOT_TESTED y la siguiente prueba de cierre.

**Acceptance Scenarios**:

1. **Given** los dos paquetes con prefijo 011, **When** se cita un FR, BR, INV o AC, **Then** cada cita incluye el paquete completo y el ID, y ninguna evidencia histórica se reescribe.
2. **Given** `specs/003-conectividad-local/AC-024..AC-027` y `specs/011-retraso-incoherente/SC-014`, **When** se publica el estado del preflight, **Then** se identifican respectivamente como pendientes de evidencia de caja negra y de verificación en producción.
3. **Given** nuevos casos reservados, **When** se registra su preparación, **Then** no se publican sus detalles ni se usan los resultados públicos como heldout.

### Edge Cases

- Si una fuente o un artefacto de evidencia no es accesible o su hash no puede verificarse, se marca como desconocido y no se reconstruye de memoria.
- Si un ID aparece en ambos paquetes 011 o está asociado a evidencia que no corresponde con la especificación de su paquete, se cita con ruta completa y se registra como discrepancia pendiente; no se resuelve editando retrospectivamente la evidencia.
- Si no hay telemetría comparable de modelo, coste, tokens o intervenciones, eficiencia y autonomía quedan NOT_EVALUATED.
- Si no existe autorización explícita, cualquier ensayo real, gasto, cambio de protección, despliegue o modificación de código queda fuera de ejecución.

## Requirements

### Functional Requirements

- **GP-FR-001**: El registro MUST delimitar la evaluación a `specs/011-retraso-incoherente/` (AC-037..AC-040 y regresión AC-041), calificando siempre los identificadores compartidos con la ruta completa del paquete, y distinguiéndola de `specs/011-unificacion-vercel/`.
- **GP-FR-002**: El informe MUST separar observaciones del preflight, afirmaciones históricas, lagunas y elementos no evaluados; MUST distinguir el SHA de main del head del PR y no presentar los checks del PR como ejecución independiente sobre main.
- **GP-FR-003**: El informe MUST registrar `specs/003-conectividad-local/AC-024..AC-027` como brecha de evidencia no cerrada y `specs/011-retraso-incoherente/SC-014` como comprobación de producción pendiente; MUST limitar cualquier conclusión al alcance citado y no otorgar puntuación agregada.
- **GP-FR-004**: Antes de un ensayo comparativo, el protocolo MUST congelar revisión, alcance, tareas, rúbrica/oráculo, manifiestos, presupuesto, modelo, runtime e identidad del evaluador, conservando sus hashes y evitando la contaminación de casos públicos.
- **GP-FR-005**: El protocolo MUST definir los tres brazos NO_EXTRA_HARNESS, SDD_ONLY y GOVERNED_HARNESS, controles de seguridad idénticos, orden contrabalanceado, `k`, criterios de parada y denominadores antes de ejecutar; MUST requerir una validación sintética o de contrato como primera fase futura, no ejecutada en este preflight.
- **GP-FR-006**: El protocolo MUST especificar medidas separadas para resultado funcional, fiabilidad, independencia/reconstrucción, coste total y por tarea aceptada, recuperación, cobertura de obligaciones, trazabilidad y seguridad; falsos bloqueos benignos y violaciones críticas se informan por separado.
- **GP-FR-007**: El registro MUST mantener NOT_ASSESSED, NOT_TESTED y NOT_EVALUATED donde corresponda, incluir una siguiente prueba de cierre, y no publicar transcripciones crudas ni detalles de casos reservados.
- **GP-FR-008**: Este paquete MUST conservar el estado preflight: no ejecuta comparación real, no incurre en gastos, no cambia reglas de rama, código, despliegue ni cuentas externas, y no implica autorización futura.

### Key Entities

- **Observación**: Afirmación verificable con fuente, revisión o fecha, y límite de lo que demuestra.
- **Obligación**: Requisito o criterio identificado mediante paquete y nombre completo, con estado y evidencia asociados.
- **Brazo**: Modalidad de construcción que participa en la comparación bajo condiciones controladas comunes.
- **Manifiesto congelado**: Conjunto versionado de entradas, configuración, oráculo, identidad y presupuesto previo a la ejecución, identificable por hashes.
- **Caso reservado**: Entrada de evaluación bajo custodia autorizada que no se publica ni se deriva de resultados públicos.

## Success Criteria

### Measurable Outcomes

- **GP-SC-001**: El 100% de las referencias a identificadores BR/FR/INV/AC de los dos paquetes 011 en el informe y protocolo incluyen la ruta completa del paquete.
- **GP-SC-002**: Cada observación del preflight tiene fuente y revisión/fecha o se marca explícitamente como no verificada; no se presenta ningún check del PR como ejecución nueva sobre main.
- **GP-SC-003**: `specs/003-conectividad-local/AC-024..AC-027`, `specs/011-retraso-incoherente/SC-014`, seguridad, eficiencia y ejecución real mantienen estados que distinguen evidencia disponible de pendientes; el informe no produce una puntuación organizacional.
- **GP-SC-004**: Los criterios de congelación, comparación y métricas quedan definidos antes de cualquier ensayo real, y ningún ensayo real comienza sin autorización explícita.
- **GP-SC-005**: El registro de preflight y el protocolo no contienen transcripciones crudas ni detalles de casos reservados.

## Assumptions

- El comentario del propietario del 2026-12-21 es la fuente declarada del preflight y de la huella del informe JSON, que se conserva en el espacio personal del propietario, no en este repositorio.
- La fecha de revisión base y los hashes externos citados se registran como datos reportados por el propietario; el trabajo actual no vuelve a ejecutar el CLI ni verifica la disponibilidad actual de los enlaces externos.
- “Cerrar `specs/003-conectividad-local/AC-024..AC-027`” requiere evidencia independiente nueva; el preflight documental por sí solo no los cierra.
- La autorización para ensayo real, gastos, cambios de protección de rama, despliegue o cambios de cuenta requiere una decisión humana posterior y separada.

## Out of Scope

- Ejecutar cualquier modalidad de construcción o evaluación real, incluidos ensayos con el producto o modelos.
- Crear, revelar o evaluar los casos heldout; publicar el informe JSON personal del propietario.
- Certificar el producto completo, el feed de producción o la mitigación de incidentes ferroviarios.
- Modificar evidencias históricas, la aplicación, evaluadores, workflows, protección de rama, despliegues o cuentas externas.
