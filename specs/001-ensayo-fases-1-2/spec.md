# Especificación: Ensayo de reconstrucción y vigilancia (fases 1 y 2)

**Paquete**: `001-ensayo-fases-1-2` · **Creado**: 2026-12-17 · **Estado**: Divulgación
**Retrospectivo**: sí — el trabajo se hizo el 2026-12-17 (21:55–22:45 CET) antes de adoptar Spec Kit. Este paquete lo divulga; no lo presenta como planificado con Spec Kit. Las especificaciones de dominio sí existían antes del código: capas SPECTRA 00–11 (v0.2) y 13.

## Objetivo
Medir cuánto puede reconstruir un agente a partir de especificaciones SPECTRA, y ampliarlo con una capa de vigilancia con revisión humana, con evaluación independiente de caja negra.

## Historias
- **US-E1**: Como autor de specs quiero saber si las capas 00–11 bastan para reconstruir la app, medido por criterios objetivos.
- **US-E2**: Como responsable quiero que una ampliación (vigilancia) se construya y evalúe igual, sin romper lo anterior.

## Requisitos
- **FR-001**: Completar las capas 00–11 con los huecos detectados en la revisión (tabla de provincias por zona, reloj de frescura, corte de 760 px, indicador central, viewBox y teclado) a partir del comportamiento observable de la app de referencia en producción.
- **FR-002**: Un agente reconstructor con contexto limpio recibe solo las capas 00–11, `ensayo/HARNESS.md` y fixtures sintéticos, y entrega la app en `app/` con `DUDAS.md` y `TRAZA.md`.
- **FR-003**: Un agente evaluador que no ve el código escribe pruebas de caja negra de AC-001..AC-011 con casos reservados propios y las valida antes con un mutante.
- **FR-004**: Capa `.spectra/13-vigilancia.md` (BR-011..020, INV-006..009, AC-012..016) construida por un reconstructor y evaluada por otro evaluador, con regresión de la fase 1.
- **FR-005**: Demo pública con simulación sobre geografía real, etiquetada como simulación en todo momento.

## Criterios de éxito
- **SC-001**: AC-001..AC-011 pasan en la evaluación independiente.
- **SC-002**: AC-012..AC-016 pasan y AC-001..AC-011 siguen pasando con la app ampliada.
- **SC-003**: Cada batería detecta al menos un mutante antes de usarse.

## Fuera de alcance
Datos reales (fase 3), atribución de causas, cualquier uso como sistema de seguridad.
