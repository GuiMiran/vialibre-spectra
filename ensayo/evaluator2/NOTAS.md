# Notas del evaluador, fase 2 (AC-012..AC-016): supuestos

Fuentes leídas: `specs-fase2/13-vigilancia.md`, `specs/` 00–11, `HARNESS.md` y `evaluator/` (solo para reutilizar su infraestructura, sin modificarla). No he leído `candidate/` ni `candidate-v2/`. Los datos son propios y están en `reserved/`. Se regeneran con `python reserved/generar.py`, que además comprueba las distancias del diseño.

## Infraestructura (heredada de la fase 1)
- Reloj congelado en T0 = 2027-03-08T09:00:00Z con `page.clock.install` + `pause_at`. La k-ésima consulta a `/api/estado` se sirve en T0+20·k s, con `generado` = T0+20·k s (desfase 0) y fuente fresca (edad 10 s), así que BR-015 nunca se dispara. Si hay más consultas que instantáneas, se repite la última.
- El servidor estático, `page.route`, la visibilidad redefinida y el registro de evidencias jsonl son los de la fase 1. Están **copiados** en `test_vigilancia.py`, porque importar `test_acceptance.py` haría que pytest recogiera también sus pruebas.
- Contexto con viewport de 1280 px, `timezone_id="UTC"` y `locale="es-ES"`. El aviso inicial se cierra si aparece.

## Supuestos sobre la interfaz del panel
- **Abrir el panel.** Si `panel-avisos` no está visible, se pulsa `contador-avisos`.
- **Qué es un aviso.** Cuenta cada `[data-testid=aviso]` dentro de `panel-avisos` que no esté oculto (`[hidden]`, `display:none` ni `visibility:hidden`). Los avisos resueltos y revisados deben seguir en el panel: el registro los conserva (BR-016) y AC-014/AC-015 piden ver su estado.
- **Evidencias.** Se cuentan los `[data-testid=evidencia]` del DOM del aviso, aunque estén plegados.
- **Controles.** `nota`, `confirmar` y `descartar` se buscan primero dentro del aviso. Si no están ahí, se pulsa el aviso para seleccionarlo y se usa el control visible del panel. El `operador` se rellena con `fill` + Tab antes de decidir.
- **Tipos.** `data-tipo` debe valer exactamente `parado`, `congelado` o `salto`, y `data-estado` exactamente `abierto`, `resuelto` o `descartado`, como en la lista de selectores.

## Supuestos por criterio
- **AC-012.** El tren A (31012, AVE) está parado en (340,600), a 40 u de «Córdoba Sintética» (la estación más cercana; la siguiente está a más de 100 u). Tiene `kmh` 0 y `ts` = t, t+150, t+310, con t = T0−800 s, servidos en k=0,1,2. El tren B (31003) es igual, pero a 10 u de «Valladolid Campo Sintético». Hay además dos trenes normales que se mueven a 1 u/s. Tras k=2 se exige:
  - exactamente 1 aviso `parado`, de 31012, con 3 evidencias;
  - una `explicacion` que contenga el nombre de la estación (se ignoran tildes y mayúsculas);
  - ningún aviso para B;
  - y, según mi lectura de «hay exactamente un aviso», ningún otro aviso en el panel.
- **Relación entre instantáneas y evidencias.** Los `ts` de A avanzan 150 s por consulta aunque las consultas estén separadas 20 s. Así cada instantánea trae un `ts` distinto y «tres evidencias» equivale a «tres instantáneas». Todos los `ts` quedan por debajo de `generado`.
- **AC-013.**
  - Salto: C (32020) pasa de x=100 a x=400 con `ts` separados 20 s (15 u/s) entre k=0 y k=1, y después avanza a 1 u/s. Se exige el aviso `salto` tras k=1 y que siga constando (una sola vez) al final.
  - Congelado: D (33007) tiene `ts` = T0 y `kmh` 120 en k=0..16. En k=16, `generado` − `ts` = 320 s, lo mismo que el tiempo desde la primera vez que se vio, así que las dos lecturas de BR-013 coinciden. Se exige el aviso `congelado` tras k=16.
  - Lo que haya en k=15 (300 s, que no es «más de 300») solo se registra, sin exigir nada, porque un candidato que evalúe con temporizador podría avisar en el segundo 301.
  - El estado del aviso de salto no se exige: la condición es momentánea y puede resolverse en la instantánea siguiente.
- **AC-014.** Mismos datos que AC-012. En k=3 y k=4 la condición continúa (`ts` t+460 y t+610). En k=5 llega `kmh` 60 en la misma posición. Se exige:
  - tras k=4: un solo aviso `parado` de 31012, en estado `abierto`;
  - tras k=5: un solo aviso, con exactamente 5 evidencias (la instantánea que resuelve no añade evidencia) y en estado `resuelto`.
- **AC-015.** Tras k=2 hay un aviso `parado` abierto. Se rellena el operador «Guardia A», se escribe la nota «Parada técnica prevista», se pulsa `descartar` y se recarga en el mismo contexto. Al recargar el historial en memoria se pierde (BR-011), y las consultas posteriores repiten k=2. Se exige:
  - el aviso en `descartado`;
  - que el operador, la nota y la hora HH:MM (UTC) de `Date.now()` en el momento de decidir aparezcan en el texto del aviso o del panel. El formato de la hora no está especificado y solo se comprueba HH:MM;
  - INV-008, visto desde fuera: exactamente 1 aviso confirmado o descartado, porque se tomó 1 decisión.
- **AC-016.** Escenario integral de 17 instantáneas con:
  - A, parado y resuelto en k=5;
  - B, parado junto a una estación;
  - C, con salto;
  - D, congelado en k=16;
  - cinco trenes más: 34030 AVE +30, 39040 desconocido (p=77) +40, 34005 Avlo +5 (destino sin provincia), 34097 LD −3 y 34000 AVE 0.

  La revisión es descartar el aviso `congelado` de D como «Guardia A» con la nota, y después exportar con `expect_download`.
  - **«Idénticos a una ejecución sin vigilante».** El vigilante no se puede desactivar, así que el valor de referencia se calcula a partir de los datos con BR-002..BR-004 y BR-009 (`generar.py`, `esperado_lista`): filas [34030, 32020, 31012, 33007, 34005], `total-mapa` 8, `total-retrasos` 5 y `mediana` 7. Se compara en k=0, en k=16 (con avisos abiertos) y tras la revisión. Los marcadores solo se registran.
  - **JSON exportado.** Se exige:
    - un objeto con `avisos` y `revisiones`;
    - cada aviso con id, tipo, tren, estado, `evidencias` como lista no vacía y explicación (se acepta `explicación` o `explicacion`);
    - avisos de tipo parado/salto/congelado de 31012/32020/33007, reconociendo el tipo por su prefijo («parad», «salto», «conge»);
    - cada revisión con aviso (que debe existir), decisión (`decisión` o `decision`), operador y hora;
    - una revisión de «Guardia A» con la nota y una decisión que contenga «descart»;
    - que todo aviso confirmado o descartado tenga revisión (INV-008).

    Los nombres de campo se comparan sin tildes ni mayúsculas.
  - **INV-009.** El texto de `panel-avisos` no contiene «accidente» ni «emergencia» (se ignoran tildes y mayúsculas). La atribución de causas no se puede comprobar automáticamente y no se prueba.

## Lagunas de spec detectadas
- No se define cómo se abre el panel ni si los controles de revisión van en cada aviso o son globales. Lo cubren los supuestos anteriores.
- No se dice si una instantánea repetida con el mismo `ts` cuenta como evidencia nueva. Los datos lo evitan.
- No está claro si el reloj de BR-013 se mide como «reloj del servidor − `ts`» o como «tiempo desde que se vio por primera vez». Los datos hacen que ambas coincidan.
- No se fija el formato de la hora de revisión ni la zona horaria (se asume UTC), ni el nombre del fichero exportado.
- No se dice si tras una revisión debe reabrirse un aviso cuando la condición persiste. No se prueba: la revisión se hace al final.
- POL-006 (orden), POL-007 (umbrales visibles), BR-018 (correcciones), BR-019 (fallo de almacenamiento) y BR-020 (selección) no tienen criterio de aceptación y no se prueban. `aviso-limites` solo se registra.

## Ejecución y estados
- `run_eval.py` ejecuta `test_vigilancia.py` y la suite de la fase 1 (`evaluator/test_acceptance.py`, sin modificarla) con el mismo `CANDIDATE_DIR`. Genera `junit_*.xml`, `evidence_*.jsonl`, `pytest_*.log`, `results.json` y `results.md`.
- Los estados por criterio son los de la fase 1: pasa, falla y sin evidencia. AC-011 se recalcula sobre AC-001..AC-016: pasa si cada criterio tiene entrada, esperado y observado.
