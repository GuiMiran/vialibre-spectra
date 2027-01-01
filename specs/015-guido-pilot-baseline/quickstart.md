# Guía de validación documental: 015-guido-pilot-baseline

Esta guía comprueba el preflight y el protocolo como documentos. No ejecuta la app, los evaluadores, la auditoría externa ni ninguno de los brazos del piloto.

## Revisión manual

1. Confirmar que cada requisito del paquete de retrasos se cita como `specs/011-retraso-incoherente/<ID>` y nunca como `011/<ID>`; identificar `specs/003-conectividad-local/AC-024..AC-027` por su propia ruta.
2. Confirmar que los SHA de main, del head del PR, del informe y del auditor están diferenciados y asociados a sus fuentes.
3. Confirmar que `specs/003-conectividad-local/AC-024..AC-027` siguen abiertos, `specs/011-retraso-incoherente/SC-014` figura pendiente y los checks del PR no se describen como evaluación nueva sobre main.
4. Confirmar que el informe no contiene datos reservados, transcripciones, puntuación agregada ni conclusiones de producción.
5. Confirmar que `protocol.md` distingue campos pendientes de parámetros aprobados y no presenta el contrato/sintético ni un ensayo real como ejecutados.

## Comprobación de orden del paquete

Tras guardar el paquete en un commit, ejecutar `python3 harness/check_change.py <base> <head>` con los SHA del rango revisado. El resultado comprueba higiene y orden del paquete; no valida la verdad de las afirmaciones ni ejecuta el piloto.

## Resultado esperado

La revisión confirma trazabilidad completa para las observaciones incluidas, conserva los estados no evaluados y deja explícito que ninguna ejecución real fue realizada o autorizada. Cualquier duda de significado se mantiene registrada para revisión humana.
