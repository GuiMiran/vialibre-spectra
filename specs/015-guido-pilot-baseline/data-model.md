# Modelo de evidencia: 015-guido-pilot-baseline

El modelo es documental. No almacena transcripciones ni los casos heldout.

## Observación

- `claim`: afirmación breve y verificable.
- `source`: ruta o URL y, cuando se conoce, hash/SHA exacto.
- `observed_at`: fecha declarada de la observación.
- `scope`: candidato, paquete y criterio al que aplica.
- `status`: observado, declarado históricamente, no evaluado, no probado o pendiente.
- `limits`: aquello que la observación no demuestra.

Una observación sin fuente o identidad exacta permanece no verificada.

## Obligación

- `package`: ruta completa del paquete, nunca solo `011`.
- `identifier`: FR, BR, INV, AC o SC local a ese paquete.
- `evidence`: referencias a observaciones que sí pueden respaldarla.
- `status`: cubierto, brecha, NOT_ASSESSED, NOT_TESTED o NOT_EVALUATED.

No se hereda evidencia entre paquetes por coincidencia de identificador.

## Ejecución comparativa futura

- `arm`: NO_EXTRA_HARNESS, SDD_ONLY o GOVERNED_HARNESS.
- `manifest_hashes`: hashes de revisión, tareas, rúbrica/oráculo, manifiesto, configuración y artefactos congelados.
- `controls`: identidad del evaluador, seguridad mínima, presupuesto, runtime y orden contrabalanceado.
- `k_and_stops`: número de repeticiones y criterios de parada, fijados antes del ensayo.
- `outcomes`: métricas separadas por tarea y brazo; no se agrega a puntuación única.

En este paquete `manifest_hashes`, `k_and_stops` y `outcomes` no tienen valores porque no existe ensayo autorizado ni ejecutado.
