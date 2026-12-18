# Evaluador paquete 011 · notas y supuestos

Batería de caja negra para AC-037..AC-040 y la regresión AC-041. Escrita sin leer `app/`, DUDAS ni TRAZA. Fuentes: `specs/011-retraso-incoherente/spec.md`, `.spectra/15-horario.md` (BR-032..BR-039, INV-015) y `ensayo/HARNESS.md` (fase 3, paquetes 010 y 011). La infraestructura se copió de `evaluator5/test_retrasos.py` y `evaluator5/run_eval.py`, sin importarla. Las paradas y posiciones salen de los casos de `evaluator5/reserved/`, no de `app/rodalies/data/`.

## Ejecución
```
python ensayo/evaluator6/reserved/generar.py                        # regenera los casos (opcional)
python ensayo/evaluator6/run_eval.py --candidate app --out DIR       # AC-001..AC-041 (unos 10 min)
python ensayo/evaluator6/run_eval.py --candidate app --out DIR --solo-011   # solo AC-037..AC-040
CANDIDATE_DIR=app python -m pytest ensayo/evaluator6/test_incoherentes.py -q
```
La regresión ejecuta `evaluator5/run_eval.py` sin modificarlo; ese script lanza `evaluator3` (y, por dentro, `evaluator/` y `evaluator2/`) y `evaluator4`. La salida queda en `DIR/regresion-evaluator5/`. Sus filas AC-001..AC-036 se copian tal cual.

## Infraestructura
- Es la misma que en evaluator5: servidor estático propio, `rodalies/index.html`, relé (`…/posiciones`, `…/retrasos`) y horario (`…horario-rodalies.json`) interceptados, y un turno extra de 20 s tras la carga del horario.
- **T0 = 2026-12-18T13:10:00Z, que son las 14:10 en Madrid** (en evaluator5 eran las 13:40). Así la llegada prevista de AC-037 (14:13) queda en el futuro, como en producción. El navegador sigue en zona UTC.
- El marcador se lee con `data-ret-incoherente`. `total-retrasos` y `mediana` se comparan solo por sus dígitos.

## Casos (reserved/)
| Caso | Tren | Entrada | Esperado |
|---|---|---|---|
| ac037 | 28470 (`5151V28470R2`) | viaje 06:52–08:11; parada a las 07:58; llegada prevista 14:13 (estimado +375; 362 min tras la última) | `desconocido`, `data-ret-incoherente="true"`, ficha ⊇ «dato incoherente del feed», fuera de llegadas, sin «+375 min» |
| ac037 | 28612 | viaje terminado a las 11:40, parada a las 11:00, llegada 14:20: estimado +200 (≤ 240), 160 min tras la última | incoherente **solo por BR-038** (prueba `test_ac037_regla_viaje_terminado_br038`) |
| ac037 | 25870 (control) | estimado +7 | `leve`, «+7 min», en llegadas; `total-retrasos` = 1, `mediana` = 7 |
| ac038 | 15301 | última 15:30; parada 12:40, llegada 14:20 (+100) | `grave`, «+100 min», en llegadas, no incoherente; `total-retrasos` = 1 |
| ac039 | 25602 | estimado +250, solo 80 min tras la última (no lo marca BR-038) | incoherente |
| ac039 | 15644 | `delay` publicado 15000 s (+250) | incoherente |
| ac039 | 28711 | estimado −35 | incoherente, sin «35 min adelantado» |
| ac039 | 25870 (control) | +7 | `total-retrasos` = 1, `mediana` = 7 |
| ac039_limites | 28802 / 25904 | estimado exactamente +240 y −30 | coherentes: `grave` «+240 min» en llegadas; `normal` «30 min adelantado» fuera de llegadas |
| AC-040 | — | ac037 / ac039 / ac038 / ac039_limites | «2 / 3 con dato incoherente»; con 0, `incoherentes` oculto o vacío |

## Supuestos
1. **Última llegada programada (BR-038)** = el valor máximo del viaje en `viajes[tripId]`. La regla se aplica solo a estimados (FR-046). En los casos de publicado y de límites, la llegada queda a menos de 120 min de la última, para que ninguna lectura de BR-038 los cambie.
2. **Límites**: «mayor de 240» y «menor de −30» son estrictos, así que +240 y −30 son coherentes. Esto se prueba aparte (`test_ac039_limites_coherentes`): si falla, es una discrepancia en el límite, no en la regla principal.
3. **Indicador central**: con un único retraso coherente (+7), la mediana debe ser 7 sea cual sea el conjunto que use (todos los trenes con dato o solo los retrasados). Si se cuentan los incoherentes, sale otro valor.
4. **Textos**: igual que en evaluator5 (sin mayúsculas, tildes ni espacios de más). «dato incoherente del feed» se exige en la `ficha` (AC-037 dice «la ficha dice»), no basta con el marcador. «N con dato incoherente» se busca con N exacto, sin dígitos delante. No se exige nada de `ficha-retraso-fuente` para un incoherente, porque la spec no lo fija.
5. **«no lleva `ret`»**: es estado interno. Se comprueba de forma indirecta: el valor incoherente («+375 min», «+250 min»…) no aparece ni en la fila ni en la ficha.
6. **AC-041**: pasa si pasan AC-001..AC-036, salvo los agregados AC-011, AC-023 y AC-036 **y salvo AC-024..AC-027**. Estos cuatro siguen «sin evidencia», porque no hay batería de caja negra del paquete 003, y **no cuentan para AC-041**. Con `--estricto-041` sí se exigen, y AC-041 quedaría «sin evidencia». El hueco ya estaba anotado en evaluator5.
7. Un mutante sin la regla de viaje terminado también rompe `test_ac037_viaje_terminado`, aunque ahí el tren 28470 sigue siendo incoherente por el tope. El motivo es que el tren 28612 sí cuenta en `total-retrasos`, porque está en la misma página. Es intencionado: INV-015.

## Validación (mock desechable en /tmp/mock011, no entregado)
El mock se escribió solo desde la spec y HARNESS, y pasa 9 de 9. Mutantes:

| Mutante | Debe fallar | Fallaron |
|---|---|---|
| sin regla de viaje terminado (BR-038) | AC-037, AC-040 | `test_ac037_viaje_terminado` (total 2), `test_ac037_regla_viaje_terminado_br038`, `test_ac040_contador[ac037]` |
| tope a 300 en vez de 240 | AC-039, AC-040 | `test_ac039_tope_absoluto` (25602 y 15644), `test_ac040_contador[ac039]` |
| incoherentes contados en la mediana | AC-037, AC-039 | `test_ac037_viaje_terminado`, `test_ac037_regla_viaje_terminado_br038`, `test_ac039_tope_absoluto` |

En cada mutante, el resto de las pruebas siguió pasando.
