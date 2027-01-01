# Investigación: 015-guido-pilot-baseline

## Decisión: tratar el resultado como preflight, no como evaluación

- **Decisión**: Registrar como observaciones únicamente los datos aportados para el preflight del 2026-12-21. No reejecutar la CLI ni afirmar que los enlaces remotos o el informe conservado fuera del repositorio se han verificado en este cambio.
- **Rationale**: El alcance declara “preflight / not executed”. La fuente informa una auditoría metadata-only con informe `guido-scale-v0.1`, SHA-256 `6574514bc07f13c7065d578b74b4fddd5e774041f4bb5d049bdf0171548e4f39`, validado contra Draft 2020-12 y releído. Esto acredita lo que reporta la fuente, no una reproducción independiente presente.
- **Alternatives considered**: Incluir el informe JSON en el repositorio o volver a correr la herramienta. Se descartan: el informe se conserva en el espacio personal del propietario y el alcance no autoriza ejecución adicional.

## Decisión: identificar artefactos por paquete y SHA

- **Decisión**: Citar los requisitos con rutas completas, diferenciando `specs/011-retraso-incoherente/` de `specs/011-unificacion-vercel/`; asociar evidencias a la revisión que dicen evaluar.
- **Rationale**: Los dos paquetes usan FR-046..049 y AC-037..039. Además, `specs/011-unificacion-vercel/evidence.md` presenta una tabla con BR-038..041 e INV-015 que no aparecen en su propia especificación y se solapan con el paquete de retrasos. No se reescribe esa evidencia: se conserva la anomalía como discrepancia observada.
- **Alternatives considered**: Renumerar ahora los documentos históricos o asumir que el número del requisito resuelve su identidad. Se descartan para no cambiar retrospectivamente referencias ni fingir una resolución acordada.

## Decisión: bloquear la comparación real

- **Decisión**: Definir los datos y controles que deben congelarse, los tres brazos, los denominadores y las medidas; dejar sin valor fijado los parámetros del ensayo que aún requieren acuerdo y autorización.
- **Rationale**: La especificación exige comparar las modalidades, pero marca el estado como preflight y no autoriza gastos ni ejecución. No debe inventarse un valor para `k`, presupuesto, modelo, runtime o identidad del evaluador.
- **Alternatives considered**: Completar estos valores por defecto o iniciar primero el brazo sintético. Se descartan en este paquete: incluso el protocolo sintético no debe confundirse con una ejecución real; su preparación futura requiere congelación previa.
