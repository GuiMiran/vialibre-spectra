# Evidencia: conectividad local del relé

## Trazabilidad

| Requisito | Implementación | Comprobación local | Resultado |
| --- | --- | --- | --- |
| FR-014 | `app/rodalies/adaptador.js` | revisión de la URL configurable del relé | se conserva la configuración explícita |
| FR-015 / AC-024 | `app/dev-server.js` | `/api/base`, `/api/red` y `/api/estado` sin `FIXTURES` | 200 |
| FR-017 / AC-025 | `app/dev-server.js`, `app/rodalies/adaptador.js` | `/rele/posiciones`, `/rele/retrasos` | 200 con feeds reales |
| FR-016 / AC-026 | `rele/worker.js` | `test/local-connectivity.test.mjs` | origen local reflejado; origen ajeno sin ACAO |
| FR-017 / AC-027 | `app/rodalies/adaptador.js` | revisión de selección por hostname | proxy solo en localhost y 127.0.0.1 |

## Ejecución local

- `node --test test/local-connectivity.test.mjs`: 2 pruebas, 2 correctas.
- `node --check app/dev-server.js`: correcto.
- `node --input-type=module --check < rele/worker.js`: correcto.

## Límite

El código de `rele/worker.js` queda preparado, pero no se ha desplegado ni se ha
modificado ninguna cuenta externa. La vista local no depende de ese despliegue
porque usa el proxy del servidor de desarrollo.
