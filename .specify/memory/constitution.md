# Vía libre · SPECTRA Constitution

## Core Principles

### I. Especificación antes que código (INV-SDD-001)
Todo cambio empieza con un paquete de Spec Kit en `specs/NNN-nombre/` (spec.md, plan.md, tasks.md) confirmado en un commit propio antes de cualquier implementación. Las capas SPECTRA de `.spectra/` son la fuente de verdad del dominio; Spec Kit organiza el cambio. Un cambio sin paquete se divulga como historia y se revisa contra un paquete nuevo; nunca se antedatan evidencias.

### II. Evidencia independiente
Quien construye no se evalúa. Las pruebas de aceptación son de caja negra, las escribe un agente o persona que no ha visto el código, con datos reservados, y se validan antes con al menos un mutante que deba fallar. Los resultados que cuentan son los de CI para el commit exacto; los locales son orientativos.

### III. Honestidad sobre los límites
La app es informativa: no es un sistema de seguridad ferroviaria ni sustituye a Renfe, Adif ni a sus centros de control. Los avisos son propuestas con evidencia para revisión humana. Los datos simulados se etiquetan siempre como simulación. Nunca se dice que la app habría evitado un accidente.

### IV. Datos abiertos con atribución
Solo se usan fuentes con licencia que permita su reutilización (Renfe Data, CC BY 4.0; Natural Earth, dominio público) y la atribución es visible en la interfaz. No se reutiliza código ni datos del producto de referencia Vía libre de Álvaro Hernández; solo su comportamiento observable, con atribución.

### V. Contexto mínimo, coste mínimo
Cada agente recibe un paquete de contexto con las rutas y extractos que necesita, no el repositorio entero. A los modelos se les envían solo los fallos relevantes. Nunca se debilita una puerta ni se exponen secretos para ahorrar tokens.

## Restricciones técnicas
HTML, CSS y JavaScript vanilla con SVG, sin build ni dependencias en tiempo de ejecución. El relé de datos es un Cloudflare Worker sin secretos que solo añade CORS y caché de 15 s. Sin datos personales.

## Flujo y revisión
1. Paquete Spec Kit (specify → clarify → plan → tasks → analyze) en su propio commit.
2. Capas SPECTRA, contratos y fixtures afectados en commits posteriores y antes del código que dependa de ellos.
3. Implementación contra tasks.md; pruebas del evaluador independiente.
4. `evidence.md` con requisito → invariante → tarea → fichero → prueba → evidencia → resultado de CI.
5. Pull request revisada por el propietario. Sin merge ni despliegue automáticos.

## Governance
Esta constitución prevalece sobre otras prácticas del repositorio. Se modifica mediante un paquete de Spec Kit propio con revisión del propietario. `harness/check_change.py` comprueba orden y trazas, no el significado.

**Version**: 1.0.0 | **Ratified**: 2026-12-17 | **Last Amended**: 2026-12-17
