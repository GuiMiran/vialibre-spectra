# Implementation Plan: 015-guido-pilot-baseline

**Branch**: `015-guido-pilot-baseline` | **Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

## Summary

Registrar el preflight documental del piloto GUIDO y dejar un protocolo auditable para cualquier ensayo posterior. Este paquete no cambia aplicación ni evaluadores y no ejecuta el piloto. La evidencia distingue los dos paquetes llamados 011, conserva las referencias históricas intactas y marca explícitamente aquello que aún no está evaluado o probado.

## Technical Context

**Language/Version**: N/A; documentación.
**Primary Dependencies**: Especificaciones y evidencias versionadas; fuentes exactas consignadas en `evidence.md`.
**Storage**: Archivos Markdown del paquete; el informe JSON del preflight permanece en el espacio personal del propietario.
**Testing**: Revisión de trazabilidad, consistencia del paquete y `harness/check_change.py`; no se ejecutan tests de producto ni el ensayo.
**Target Platform**: Repositorio Git.
**Project Type**: Paquete documental Spec Kit.
**Performance Goals**: No aplica.
**Constraints**: No ejecutar código de la app o evaluación real, no revelar heldouts, no alterar evidencias históricas y no atribuir los checks del PR a main.
**Scale/Scope**: Alcance de `specs/011-retraso-incoherente/AC-037..AC-040` y regresión `specs/011-retraso-incoherente/AC-041`; los otros paquetes y el producto completo quedan fuera.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **INV-SDD-001**: pasa; el cambio es este paquete Spec Kit antes de cualquier implementación (no se planea implementar código).
- **Evidencia independiente**: pasa como límite; no se ejecuta ni se certifica evaluación independiente. El protocolo exige que un futuro evaluador separado use heldouts autorizados.
- **Honestidad de límites**: pasa; producción, `specs/003-conectividad-local/AC-024..AC-027` y resultados del nuevo protocolo se mantienen sin certificar.
- **Datos y secretos**: pasa; no se incluyen transcripciones, casos reservados, credenciales ni feed de producción.
- **Contexto/coste**: pasa; no se ejecuta agente constructor, evaluador, modelos ni ensayos con coste.

## Project Structure

### Documentation (this feature)

```text
specs/015-guido-pilot-baseline/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── protocol.md
├── tasks.md
├── evidence.md
├── DUDAS.md
└── checklists/requirements.md
```

**Structure Decision**: Documentación autocontenida en `specs/015-guido-pilot-baseline/`. No hay contratos de software externos, fuentes de app ni pruebas nuevas porque el alcance actual es un preflight documental.

## Constitution Check (post-design)

Pasa sin excepciones. El diseño entrega solo documentos en el paquete y no permite avanzar a ejecución real sin congelación y autorización humana explícita.
