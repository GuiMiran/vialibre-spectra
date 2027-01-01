# Evidencia: 015-guido-pilot-baseline

## Alcance y estado

**Estado**: preflight documental reportado el 2026-12-21; comparación real no ejecutada ni autorizada.

Este registro no es una certificación del producto ni del feed de producción. Cita el alcance de `specs/011-retraso-incoherente/`: AC-037..AC-040 y regresión AC-041. No atribuye los IDs compartidos con `specs/011-unificacion-vercel/` a un paquete sin ruta. No se modifica ninguna evidencia histórica.

## Fuentes y observaciones declaradas

| Observación | Fuente/revisión declarada | Estado y límite |
|---|---|---|
| Revisión base de main | [`0dfc6aefcdae6b5d6cf23376e48ee0ff4a4bdc62`](https://github.com/GuiMiran/vialibre-spectra/tree/0dfc6aefcdae6b5d6cf23376e48ee0ff4a4bdc62) | Reportada por el propietario; no equiparable al head del PR. |
| Head del PR de unificación | [`6c276e39228ee407d7740082f898e1bc56afbdc8`](https://github.com/GuiMiran/vialibre-spectra/commit/6c276e39228ee407d7740082f898e1bc56afbdc8), PR GuiMiran/vialibre-spectra#6 | Check de ese candidato, no una ejecución nueva en main. |
| Inventario Git | Árbol de la revisión base: 387 entradas, 307 ficheros regulares | Reportado como completo y no truncado; fue proyección de nombres, no checkout o inspección de `app/` ni suites reservadas. |
| Auditor metadata-only | CLI [`guido_auditor/cli.py`](https://github.com/GuiMiran/guido-sdd-migration-effort-scale/blob/d44f6c64b41e02aa656158b6e9dcbca815221bbb/src/guido_auditor/cli.py), blob declarado `194277dfb30a8b8fb90592087c483df88f7cc5ce`; comando `python cli.py audit metadata-only --output-dir inventory` | Datos reportados por el propietario; no reejecutado en este cambio. |
| Conteo de presencia | README 1, specs 58, CI 3, tests 12, contrato agente 1, traza 1; sin coincidencias de CONTRIBUTING/CODE_OF_CONDUCT ni SECURITY | 6/8 señales de presencia; no es puntuación de madurez. |
| Informe de auditoría | `guido-scale-v0.1`; [schema](https://github.com/GuiMiran/guido-sdd-migration-effort-scale/blob/d44f6c64b41e02aa656158b6e9dcbca815221bbb/auditor/report-schema.json), commit declarado `d44f6c64b41e02aa656158b6e9dcbca815221bbb`; SHA-256 del JSON `6574514bc07f13c7065d578b74b4fddd5e774041f4bb5d049bdf0171548e4f39` | Validación Draft 2020-12 y relectura reportadas; el JSON permanece en el espacio personal del propietario y no fue revalidado aquí. |
| Resultado documental | Calidad documental parcial, traza parcial, reglas de dominio parciales; cobertura de especificación/invariantes no evaluada; reconstrucción no probada | Observaciones del preflight, no una puntuación agregada. |
| Checks del PR | [Aceptación](https://github.com/GuiMiran/vialibre-spectra/actions/runs/50313051539/job/155195964624), [orden/trazas](https://github.com/GuiMiran/vialibre-spectra/actions/runs/50313051539/job/155195965527), [build](https://github.com/GuiMiran/vialibre-spectra/actions/runs/50312893741/job/155195418070) | SUCCESS reportado sobre el head del PR; no demuestra evaluación independiente nueva de main. |

El preflight indica que en `specs/011-retraso-incoherente/` AC-037..AC-041 quedaron NOT_EVALUATED en el nuevo protocolo. El antecedente `specs/011-retraso-incoherente/evidence.md` declara 37 criterios con evidencia, 0 fallos y 4 sin evidencia (`specs/003-conectividad-local/AC-024..AC-027`): 37/41 es cobertura de evidencia declarada, no tasa de éxito ni certificación del producto. `specs/011-retraso-incoherente/SC-014` sigue pendiente de la comprobación manual en producción.

## Obligaciones y estado

| Obligación con namespace | Estado en este piloto | Evidencia/límite |
|---|---|---|
| `specs/011-retraso-incoherente/AC-037..AC-040` | NOT_EVALUATED | El preflight no ejecutó una evaluación nueva. No se hereda el resultado histórico del head del PR. |
| `specs/011-retraso-incoherente/AC-041` | NOT_EVALUATED | La regresión histórica no equivale a la ejecución de este protocolo o SHA. |
| `specs/003-conectividad-local/AC-024..AC-027` | NOT_TESTED; brecha de evidencia no cerrada | El antecedente de `specs/011-retraso-incoherente/evidence.md` informa 4 criterios sin evidencia. Se requiere batería independiente nueva con casos reservados autorizados. |
| `specs/011-retraso-incoherente/SC-014` | NOT_TESTED; pendiente | No se verificó producción ni se consultó el feed. |
| Seguridad y gobernanza del piloto | NOT_ASSESSED | El comentario de preflight reporta que main no tenía protección/ruleset observado; no se vuelve a consultar ni se modifica configuración. |
| Eficiencia y autonomía | NOT_EVALUATED | No existe telemetría comparable de coste, tokens, modelo o intervenciones en este preflight. |
| Reconstrucción reproducible | NOT_TESTED | No se construyó ni reconstruyó un candidato. |
| Ejecución real de los tres brazos | NOT_TESTED / NOT_AUTHORIZED | Sin gasto, ejecución de modelos, cambios de ramas, código, despliegues o cuentas. |

## Trazabilidad de identificadores

Las rutas forman parte de la identidad del requisito:

- `specs/011-retraso-incoherente/spec.md` define FR-046..FR-049, BR-038/BR-039, INV-015 y AC-037..AC-041.
- `specs/011-unificacion-vercel/spec.md` define FR-046..FR-050 y AC-037..AC-039, además de referencias a INV-011, INV-013 e INV-014.
- `specs/011-unificacion-vercel/evidence.md` incluye BR-038..BR-041 e INV-015 en su traza, aunque esos IDs no están definidos en `specs/011-unificacion-vercel/spec.md`; se solapan con identificadores del ámbito de retrasos y quedan como discrepancia, no como resolución.
- `specs/003-conectividad-local/spec.md` es la fuente de `specs/003-conectividad-local/AC-024..AC-027`.

Los documentos de este paquete usan ruta completa e ID al referenciar cualquiera de estas obligaciones. No se renumeran ni editan las especificaciones o evidencias históricas.

## Traza del paquete actual

| Requisito | Tarea | Artefacto | Comprobación documental | Estado/evidencia |
|---|---|---|---|---|
| `specs/015-guido-pilot-baseline/FR-001` / `SC-001` | T002, T003, T006 | `DUDAS.md`, este archivo | Revisar cada ID junto a su ruta de paquete | Discrepancias explícitas; no se reparan referencias históricas. |
| `specs/015-guido-pilot-baseline/FR-002` / `SC-002` | T001, T007 | Este archivo | Comparar cada observación con SHA, URL o estado no verificado | Fuentes arriba declaradas por el propietario; checker documental pendiente de CI del SHA final. |
| `specs/015-guido-pilot-baseline/FR-003` / `SC-003` | T003, T005 | Este archivo, `quickstart.md` | Inspeccionar estados de brecha y producción | `specs/003-conectividad-local/AC-024..AC-027` NOT_TESTED; `specs/011-retraso-incoherente/SC-014` NOT_TESTED. |
| `specs/015-guido-pilot-baseline/FR-004`, `specs/015-guido-pilot-baseline/FR-005`, `specs/015-guido-pilot-baseline/FR-006` / `specs/015-guido-pilot-baseline/SC-004` | T004 | `protocol.md` | Comprobar que congelación, brazos, controles y métricas preceden a las puertas de ejecución | Protocolo escrito; valores de ejecución pendientes, ningún resultado de ensayo. |
| `specs/015-guido-pilot-baseline/FR-007`, `specs/015-guido-pilot-baseline/FR-008` / `specs/015-guido-pilot-baseline/SC-005` | T003..T005 | Este archivo, `protocol.md`, `quickstart.md` | Buscar estados explícitos, datos reservados y afirmaciones de ejecución | Estados no evaluados conservados; sin transcripciones ni casos reservados. |
| Orden e higiene del paquete (T007) | T007 | Paquete completo | `python3 harness/check_change.py 49252da d4bd48e0cd0819e5cb8d285db67d6ef3a970c39b` | Exit code 0; `INV-SDD-001: OK · 2 commits · paquetes ['015-guido-pilot-baseline']`. El checker también escribió un `fatal` al consultar el spec ausente en el padre del commit de creación; no afectó al resultado de salida. |

## Siguiente prueba de cierre

Tras revisión humana, definir y congelar la versión del protocolo, tareas, oráculo, manifiestos, presupuesto, modelo, runtime e identidad del evaluador. Preparar casos nuevos bajo custodia autorizada y validar el contrato en una fase sintética antes de considerar cualquier ensayo real. Esa validación y cualquier ensayo requieren autorización separada; no se declaran hechos en este informe.
