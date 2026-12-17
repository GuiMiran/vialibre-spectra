# Plan (retrospectivo): 001-ensayo-fases-1-2

**Retrospectivo**: describe cómo se hizo, no un plan previo.

## Enfoque
- Specs v0.2: se leyó el comportamiento observable de la app de referencia en producción (no su código fuente en el repositorio) para cerrar los huecos de BR-003, BR-005, BR-007, BR-009, BR-010 y POL-002.
- Arnés: `ensayo/HARNESS.md` fija los selectores `data-testid` compartidos; los fixtures sintéticos (`ensayo/fixtures`) usan un plano inventado.
- Agentes: reconstructor y evaluador lanzados en paralelo con contextos separados (mismo modelo, Claude). El evaluador no leyó `app/`; el reconstructor no leyó `ensayo/evaluator*`.
- Fase 2: mismo patrón con `.spectra/13-vigilancia.md`; el vigilante es un módulo puro (`app/vigilante.js`).
- Demo: `ensayo/demo/` sirve la app con un simulador local (`sim.js`) sobre Natural Earth; banda «Simulación ×20».

## Estructura
`app/` producto · `ensayo/` arnés, fixtures, evaluadores, resultados y demo · `.spectra/` dominio.
