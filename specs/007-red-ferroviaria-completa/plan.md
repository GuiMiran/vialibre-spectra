# Implementation Plan: Red ferroviaria completa

**Branch**: `feature/red-ferroviaria-completa` | **Date**: 2026-12-18 | **Spec**: [spec.md](./spec.md)

## Summary

Ampliar `/api/red` desde una red manual de 84 segmentos a una geometría ferroviaria validada que conserve el contrato actual y mantenga cada marcador sobre un segmento. La fuente principal será el GTFS oficial de Renfe con CC BY 4.0, y se podrá justificar una fuente abierta complementaria si el GTFS no aporta cobertura física suficiente.

## Technical Context

**Language/Version**: JavaScript ES moderno, Node.js 22

**Primary Dependencies**: servidor local sin framework para desarrollo; código SVG vanilla

**Storage**: archivos JSON estáticos versionados en `app/` o `ensayo/fixtures/`

**Testing**: Node test runner y Playwright con validación DOM/HTTP

**Target Platform**: navegador escritorio/móvil y servidor local

**Project Type**: web application con API estática

**Performance Goals**: 252 o más segmentos; carga inicial sin retraso perceptible

**Constraints**: Sin dependencias nuevas en el navegador; conservar contratos y fallback de red anterior

**Scale/Scope**: península y principales corredores ferroviarios usados por el visor

## Constitution Check

- SDD: se ejecuta specify → clarify → plan → tasks → analyze antes de implementación.
- Especificación antes que código: paquete 007 creado y pendiente de commit propio.
- Evidencia independiente: las pruebas se escribirán como caja negra con datos reservados.
- Datos abiertos: GTFS Renfe CC BY 4.0, con atribución visible.
- Arquitectura: HTML/CSS/JavaScript SVG vanilla; sin secretos ni datos personales.

## Project Structure

### Documentation (this feature)

```text
specs/007-red-ferroviaria-completa/
├── spec.md
├── research.md
├── data-model.md
├── quickstart.md
├── plan.md
├── tasks.md
├── contracts/
│   └── api-red.md
└── checklists/
    └── requirements.md
```

### Source Code (repository root)

```text
app/
├── app.js
├── dev-server.js
├── index.html
└── style.css

ensayo/scripts/
└── new rail conversion script

test/
└── railway-network.test.mjs
```

**Structure Decision**: Mantener una sola aplicación vanilla y añadir un conversor de red separado para generar el JSON estático versionado. No se crea una base de datos ni una dependencia de cliente.

## Complexity Tracking

- **Nueva conversión de GTFS**: necesaria para normalizar horarios, estaciones y geometría en un contrato estable.
- **Alternativa rechazada**: escribir segmentos manualmente no escala ni conserva trazabilidad.
