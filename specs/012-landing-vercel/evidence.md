# Evidencia: 012-landing-vercel

**Estado**: candidato. Comprobación del constructor, **no independiente**. Evaluación independiente (T005) y preview en Vercel (T006) PENDIENTES.

| Requisito | Implementación | Evidencia | Estado |
|---|---|---|---|
| FR-050 / AC-042 | `landing/index.html` | Render local 1440×900 y 390×844 sin errores de página ni desbordamiento horizontal; `/?scope=rodalies` → `/rodalies/` | PASS constructor |
| FR-051 / AC-046 | `scripts/build-preview.mjs` | `test/release-011.test.mjs` (AC-037 ampliado): landing en `/`, `espana/`, `rodalies/`, enlaces cruzados | PASS local (`npm run test:release`: 26/26) |
| FR-052 / AC-045 | `landing/cifras.json` | Cada `data-cifra` tiene clave con fuente; ninguna afirmación «sin escribir una sola línea de código» | PASS constructor |
| FR-053 | `rodalies/config-vercel.js` (Change 011) | Sin cambios en este paquete | N/A (cubierto por Change 011) |
| FR-054 | `landing/index.html` | Enlaza `/espana/` y `/rodalies/`; ningún enlace a `/app/` | PASS constructor |
| AC-043 | `landing/index.html` sección «Cómo está construido» | Cuatro tarjetas con enlace a su evidencia | PASS constructor |
| AC-044 | `landing/index.html` | «Lo que no es» y atribución Renfe (CC BY 4.0), IGN, Álvaro Hernández | PASS constructor |
| AC-047 | Sin cambios en `app/` | Regresión no ejecutada en este paquete | NOT_EVALUATED |
| SC-015 | — | Evaluación independiente pendiente | PENDING |
| SC-016 | — | Preview en `guidosof/via-libre` por el propietario | PENDING |

La captura de la landing es la app de Rodalies ejecutada en local con la grabación real de Renfe del 18/12/2026 (`vialibre-qa`, `domain-pack/data/rodalies-rt-2026-12-18T1434.json`), y el pie de foto lo dice.

## Cambios protegidos
Ninguno en `harness/`, `.github/`, `.specify/memory/`, `AGENTS.md` ni `CLAUDE.md`. Se modifica `test/release-011.test.mjs` (prueba de Change 011) para la nueva estructura de rutas; no se debilita ninguna aserción.

## Pendiente de unificación
Los ID de Change 011 (`specs/011-unificacion-vercel`: FR-046..050, AC-037..039; capa `.spectra/16-release.md`: BR-038..041, INV-015/016) chocan con los del paquete 011 de retrasos y con FR-050 de este paquete. Se registra; la renumeración es un cambio aparte.
