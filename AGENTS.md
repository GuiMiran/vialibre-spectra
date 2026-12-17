# Vía libre · SPECTRA — entrada para agentes

Caso de estudio de Spec-Driven Development: reconstruir y ampliar un visualizador ferroviario a partir de especificaciones SPECTRA, con evaluación independiente. Reglas del proyecto: [.specify/memory/constitution.md](.specify/memory/constitution.md). Toda mejora o corrección sigue INV-SDD-001 (Spec Kit + harness) antes de tocar la implementación.

## Leer según la tarea (carga solo lo necesario)

| Tarea | Leer primero | Implementación / comprobaciones | Registrar después |
| --- | --- | --- | --- |
| Entender el producto | `.spectra/00-vision.md`, `.spectra/01-glossary.md` | — | Dudas y alcance |
| Cambiar comportamiento | Paquete `specs/NNN-*/` activo y solo las BR/INV/OP/AC que cite | `app/` | `DUDAS.md`, `TRAZA.md` del cambio |
| Evaluar | `.spectra/11-acceptance-criteria.md`, `ensayo/HARNESS.md`, criterios del paquete | `ensayo/evaluator*/` (caja negra, sin leer `app/`) | `results.md`, `evidence.md` |
| Vigilancia | `.spectra/13-vigilancia.md` | `app/vigilante.js` | Traza |
| Rodalies en vivo | `.spectra/14-rodalies.md`, `specs/002-rodalies-en-vivo/` | `app/rodalies/`, `rele/worker.js` | Traza y evidencia |

## Ruta del constructor
1. Lee las capas aplicables y el alcance aceptado. No leas `ensayo/evaluator*/` ni resultados.
2. Conserva el comportamiento fuera del cambio aprobado. Registra conflictos entre specs, código y pruebas en lugar de resolverlos en silencio.
3. Separa lo observado, lo deseado y lo desconocido. No inventes reglas para completar un andamiaje.

## Ruta del evaluador
No leas `app/`. Escribe pruebas de caja negra con los selectores de `ensayo/HARNESS.md` y datos reservados propios. Valida la batería con un mutante antes de usarla. Marca NOT_EVALUATED lo que no puedas comprobar.

## Comandos
- `python3 harness/check_change.py <base> <head>`: orden e higiene de los paquetes de Spec Kit.
- `python3 ensayo/evaluator/run_eval.py --candidate app`: criterios AC-001..011.
- `python3 ensayo/evaluator2/run_eval.py --candidate app`: AC-012..016 más regresión.
- Requiere Python 3.11+, `pytest`, `playwright` y Chromium.

## Límites
Sin despliegues, merges ni cambios en cuentas externas sin aprobación humana. Sin secretos en el repositorio. El relé de `rele/` lo despliega el propietario.
