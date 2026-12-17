# Vigilancia de anomalías con revisión humana (ampliación propuesta)

**Alcance.** Ampliación sobre las capas 00–11. Un vigilante analiza las instantáneas sucesivas y abre avisos con evidencia para que una persona los revise. **No es un sistema de seguridad ferroviaria**: no actúa sobre la circulación, no sustituye a ASFA, ERTMS ni a los centros de control, y trabaja con datos públicos con retraso de muestreo. La interfaz lo indica de forma permanente en el panel de avisos.

## Glosario
| Término | Definición | Evitar |
|---|---|---|
| Aviso | Anomalía detectada en el feed, con evidencia y estado de revisión | Alarma, emergencia, accidente |
| Evidencia | Valores de las instantáneas que justifican el aviso, con su marca temporal | Interpretación de causas |
| Revisión | Decisión humana sobre un aviso: confirmado o descartado, con nota opcional | Acción automática |
| Estación cercana | Estación de `est` a distancia ≤ 15 unidades del plano | Andén |

## Historias
| ID | Prioridad | Historia | Aceptación |
|---|---|---|---|
| US-006 | Must | Como operador de guardia quiero ver anomalías del feed con su evidencia para revisarlas antes que nadie | AC-012, AC-013, AC-014 |
| US-007 | Must | Como operador quiero confirmar o descartar un aviso y que quede registrado quién decidió y cuándo | AC-015 |
| US-008 | Should | Como responsable quiero exportar el registro de avisos y revisiones | AC-016 |

## Reglas
- BR-011: El vigilante evalúa cada instantánea válida recibida (OP-003) junto con el historial de las últimas 30 instantáneas por tren, guardado solo en memoria.
- BR-012: **Parado fuera de estación.** Abrir aviso si un tren tiene `kmh` < 4 en una racha de instantáneas consecutivas cuyo primer y último `ts` distan al menos 300 s (al menos 3 `ts` distintos) y su posición observada no está a ≤ 15 unidades de ninguna estación de `est`.
- BR-013: **Posición congelada.** Abrir aviso si un tren sigue apareciendo con el mismo `ts` durante más de 300 s del reloj del servidor (BR-007), con `kmh` ≥ 4 en la última instantánea.
- BR-014: **Salto incoherente.** Abrir aviso si entre dos observaciones consecutivas del mismo tren con `ts` distintos la distancia en el plano dividida por el tiempo entre `ts` supera 3 unidades/s.
- BR-015: **Fuente caída prolongada.** Abrir un aviso global (sin tren) si la fuente está caída o antigua (POL-003) durante más de 600 s seguidos.
- BR-016: Como mucho un aviso abierto por tren y tipo. Si la condición persiste, se añade evidencia al aviso existente. Si la condición desaparece, el aviso pasa a «resuelto sin revisión» y se conserva en el registro.
- BR-017: Cada aviso muestra tipo, tren, número, origen y destino si existen, primera detección, última evidencia y una explicación en lenguaje claro generada desde la evidencia, sin atribuir causas. Ejemplo: «Sin velocidad en 4 instantáneas durante 6 min, a 42 unidades de la estación más cercana (Córdoba)».
- BR-018: El operador puede confirmar o descartar un aviso abierto, con nota opcional. La decisión guarda nombre del operador (texto introducido al abrir el panel), marca temporal del navegador y evidencia vigente. Las decisiones no se pueden editar; una corrección crea una nueva entrada.
- BR-019: El registro de avisos y revisiones se puede exportar como JSON y persiste en `localStorage`. Los fallos de almacenamiento se toleran avisando en el panel.
- BR-020: Seleccionar un aviso con tren selecciona ese tren en el mapa (BR-010).

## Invariantes
- INV-006: Todo aviso tiene al menos una evidencia con marca temporal y valores observados.
- INV-007: El vigilante nunca modifica datos de trenes, filtros ni la lista de llegadas.
- INV-008: Ningún aviso cambia a confirmado o descartado sin una decisión humana registrada.
- INV-009: El texto del panel nunca usa «accidente», «emergencia» ni atribuye causas.

## Contratos
### OP-005: Exportar registro
PRE · Panel de avisos abierto. POST · Fichero JSON con `avisos` (id, tipo, tren, estado, evidencias, explicación) y `revisiones` (aviso, decisión, operador, nota, hora). ERROR · Si no se puede generar, mensaje en el panel.

## Políticas
- POL-006: Ante varios avisos, ordenar por estado (abiertos primero) y después por primera detección, del más antiguo al más reciente.
- POL-007: Umbrales (4 km/h, 300 s, 15 unidades, 3 unidades/s, 600 s) configurables en una sola constante y mostrados en el panel.

## Eventos
- EVT-006: Aviso abierto → incrementar contador del panel y marcar el tren en el mapa.
- EVT-007: Aviso revisado → registrar decisión y quitar la marca si no quedan avisos abiertos del tren.
- EVT-008: Condición desaparecida → resolver sin revisión.

## Agentes y capacidades
- AG-003: Agente vigilante. Ejecuta SK-005 sobre cada instantánea. Solo propone avisos; la decisión es humana.
- SK-005: Detectar anomalías. Historial e instantánea → avisos abiertos, actualizados o resueltos con evidencia. BR-011 a BR-017, INV-006, INV-007, INV-009.
- SK-006: Registrar revisión. Aviso y decisión → entrada inmutable del registro. BR-018, BR-019, INV-008.

## Flujos
- WF-004: Vigilar y revisar. Recibir instantánea → SK-005 → actualizar panel y mapa → operador revisa → SK-006 → exportar si se pide.

## Criterios de aceptación
### AC-012: Parado fuera de estación
Traza · US-006, BR-012, BR-016, BR-017, INV-006, SK-005
- **Dado** un tren a 40 unidades de la estación más cercana con `kmh` 0 en instantáneas con `ts` en t, t+150 s y t+310 s, y otro tren igual pero a 10 unidades de una estación.
- **Cuando** se procesan las instantáneas.
- **Entonces** hay exactamente un aviso «parado fuera de estación», del primer tren, con tres evidencias y una explicación que cita la estación más cercana.

### AC-013: Salto incoherente y posición congelada
Traza · US-006, BR-013, BR-014, SK-005
- **Dado** un tren que pasa de x=100 a x=400 con `ts` separados 20 s, y otro con el mismo `ts` y `kmh` 120 durante 320 s de reloj del servidor.
- **Cuando** se procesan.
- **Entonces** hay un aviso de salto incoherente para el primero y uno de posición congelada para el segundo.

### AC-014: Resolución y no duplicación
Traza · US-006, BR-016, EVT-008
- **Dado** el aviso de AC-012 abierto y dos instantáneas más con la misma condición.
- **Cuando** llega después una instantánea con `kmh` 60.
- **Entonces** el aviso no se duplica, acumula cinco evidencias y pasa a «resuelto sin revisión».

### AC-015: Revisión humana
Traza · US-007, BR-018, INV-008, SK-006
- **Dado** un aviso abierto y el operador «Guardia A».
- **Cuando** lo descarta con la nota «Parada técnica prevista» y recarga la página.
- **Entonces** el aviso aparece descartado con operador, nota y hora, y no existe ningún aviso descartado o confirmado sin decisión registrada.

### AC-016: Exportación y límites del texto
Traza · US-008, BR-019, OP-005, INV-007, INV-009
- **Dado** los avisos de AC-012 a AC-015.
- **Cuando** se exporta el registro.
- **Entonces** el JSON contiene avisos y revisiones con evidencias, la lista de llegadas y los totales son idénticos a los de una ejecución sin vigilante, y el panel no contiene las palabras «accidente» ni «emergencia».

## Selectores de arnés (ampliación de HARNESS.md)
`panel-avisos`, `contador-avisos`, `aviso` (con `data-tipo` ∈ `parado, congelado, salto, fuente`, `data-tren`, `data-estado` ∈ `abierto, confirmado, descartado, resuelto`), `evidencia`, `explicacion`, `operador` (input), `confirmar`, `descartar`, `nota` (input), `exportar`, `aviso-limites` (texto fijo de que no es sistema de seguridad).
