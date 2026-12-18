# Tareas: 010-retrasos-rodalies

## Fase A · Dominio e infraestructura
- [ ] T001 Capa `.spectra/15-horario.md` (FR-039..FR-045) y ampliación de BR-024
- [ ] T002 Script `ensayo/scripts/horario-rodalies.mjs` con prueba sobre GTFS sintético (FR-039)
- [ ] T003 Workflow `.github/workflows/horario.yml` (diario + humo en PR) (FR-040, SC-011)
- [ ] T004 Ampliar `ensayo/HARNESS.md` con los textos y selectores de FR-045

## Fase B · Construcción (constructor)
- [ ] T005 Adaptador: carga del horario y cálculo del retraso (FR-041..FR-044)
- [ ] T006 Interfaz: fuente del retraso y día del horario (FR-045)

## Fase C · Evaluación (evaluador, en paralelo)
- [ ] T007 Batería `ensayo/evaluator5/` AC-031..AC-035 con mutantes y regresión AC-036 (SC-010)

## Fase D · Publicación y evidencia
- [ ] T008 Primera ejecución del workflow diario tras el merge y comprobación en producción (SC-012)
- [ ] T009 `evidence.md`
