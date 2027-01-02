# Especificación: URL pública y versiones históricas

**Paquete**: `015-url-canonica` · **Creado**: 2027-01-01 · **Estado**: alcance solicitado por el propietario; promoción pendiente de aprobación.
**Capas aplicables**: `.spectra/16-release.md`, BR-038, BR-047 e INV-016.

## User Scenarios & Testing

### User Story 1 — Encontrar el producto (P1)
Una persona que lee el repositorio distingue la entrada pública del producto, la aplicación original de Álvaro Hernández y las vistas históricas de evaluación.

**Prueba independiente**: revisar los enlaces y sus etiquetas en el README.

**Acceptance Scenarios**:
1. **AC-060**: El README enlaza `https://via-libre-rho.vercel.app/` como entrada pública y distingue el proyecto original y GitHub Pages/preview de evaluación.

### User Story 2 — Salir de la versión histórica sin perderla (P1)
Una persona que abre cualquiera de las vistas históricas puede reconocerla y visitar la landing de producción sin que se sustituya la aplicación histórica.

**Prueba independiente**: abrir ambas vistas históricas a tamaño móvil y de escritorio y activar el enlace.

**Acceptance Scenarios**:
1. **AC-061**: En cada vista histórica hay una etiqueta visible de versión histórica y un enlace accesible a `https://via-libre-rho.vercel.app/`, usable a 375 × 812 y 1366 × 768.
2. **AC-062**: Las rutas y controles históricos permanecen; el build de Rodalies para producción no muestra la etiqueta histórica.

### Edge Cases
- El enlace debe funcionar sin JavaScript y no redirigir automáticamente ni impedir usar la vista histórica.
- La vista base mantiene su aviso inicial; se verifica el enlace después de cerrarlo.
- El aviso no debe provocar desplazamiento horizontal ni ocultar controles en móvil.

## Requirements

### Functional Requirements
- **FR-065**: Documentar la URL canónica y distinguir referencia original, vistas históricas y previews de evaluación.
- **FR-066**: Etiquetar ambas vistas de GitHub Pages y enlazar la landing desde ellas, conservando su aplicación y navegación.
- **FR-067**: No trasladar el etiquetado histórico al artefacto de producción; mantener sin cambios relé, horarios, retrasos y URLs históricas de evidencia, fixtures, candidatos, snapshots, rollback y despliegues.
- **FR-068**: Registrar cambios y verificaciones; la aceptación independiente y promoción requieren evidencia del SHA exacto y aprobación humana.

## Success Criteria

### Measurable Outcomes
- **SC-019**: Las dos vistas muestran y permiten activar el enlace en los dos tamaños indicados, conservando controles y rutas.
- **SC-020**: El harness pasa sobre el rango de commits exacto; la aceptación independiente y la promoción no se declaran realizadas sin evidencia.

## Assumptions
- La URL indicada por el propietario es la única entrada promocional; no se cambia ningún despliegue existente.
- GitHub Pages utiliza las vistas de `app/`; Rodalies comparte su fuente con el build de producción.
