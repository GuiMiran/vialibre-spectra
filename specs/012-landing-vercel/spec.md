# Especificación: landing y despliegue en Vercel

**Paquete**: `012-landing-vercel` · **Creado**: 2026-12-18 · **Estado**: Aprobado (propietario, 22/12/2026) · ajustado a Change 011 (PR #6)

## Contexto
La demo se publicará en Vercel, con una landing para reclutadores y empresas que explique qué problema resuelve el enfoque SPECTRA + Spec Kit + harness, con los colores de la imagen de marca «Vía Libre · SPECTRA» (azul noche `#121D32`, azul pizarra `#2D3E62`, ámbar `#EBC13D`, turquesa de verificado). GitHub Pages sigue funcionando. Un despliegue en Vercel tiene otro origen, que el relé no admite por CORS; Vercel puede reenviar `/rele/*` desde su servidor.

## Ajuste tras Change 011 (PR #6, fusionado el 19/12)
Change 011 ya publica en Vercel (`guidosof/via-libre`) la vista nacional AV/LD/MD con feeds en vivo de Renfe (`vehicle_positions_LD`, `trip_updates_LD`) y Rodalies con proxy del mismo origen (`/api`). Este paquete se adapta: no añade `vercel.json` propio, la landing se publica en `/`, la vista nacional pasa a `/espana/` y Rodalies sigue en `/rodalies/` (`scripts/build-preview.mjs`). FR-053 queda cubierto por `rodalies/config-vercel.js` de Change 011. FR-054 cambia: la vista nacional ya tiene datos reales y se enlaza.

## Historias
- **US-018 (Must)**: Como reclutador quiero entender en 30 segundos qué demuestra el proyecto y verlo funcionando con datos reales.
- **US-019 (Must)**: Como revisor técnico quiero que cada cifra de la landing sea comprobable en el repositorio.

## Escenarios de aceptación
- **AC-042 · Landing**: En `/` hay una portada que explica qué hace la app (mapa en vivo, retraso de cada tren, llegadas con retraso, ficha, recorrido de líneas), con botones a `/rodalies/` y a `/espana/` y un enlace al repositorio. `/?scope=rodalies` redirige a `/rodalies/`.
- **AC-043 · Qué resolvemos**: Hay cuatro problemas con su respuesta (verificación independiente, trazabilidad, regresiones, datos reales sucios), cada uno con un enlace a su evidencia en el repositorio.
- **AC-044 · Límites y atribución**: Visibles «no es una aplicación oficial», «no es un sistema de seguridad ferroviaria» y la atribución a Renfe (CC BY 4.0), IGN y Vía libre de Álvaro Hernández.
- **AC-045 · Cifras comprobables**: Cada cifra de la landing está en `landing/cifras.json` con la ruta del fichero del repositorio que la respalda, y la landing no contiene afirmaciones absolutas no respaldadas (como «sin escribir una sola línea de código»).
- **AC-046 · Rutas en Vercel**: El build contiene la landing en `/`, la vista nacional en `/espana/` (pestaña España → `/espana/`, pestaña Rodalies → `/rodalies/`) y Rodalies en `/rodalies/` (enlace España → `../espana/`), que sigue leyendo `/api` del mismo origen.
- **AC-047 · Regresión**: AC-001..AC-041 siguen como antes.

## Requisitos
- **FR-050**: `landing/index.html` estática, sin dependencias de ejecución salvo una fuente de Google Fonts, accesible (contraste AA, foco visible) y adaptable a móvil.
- **FR-051**: `scripts/build-preview.mjs` publica `landing/` en `/`, `deployment/live/public/` en `/espana/` y Rodalies en `/rodalies/`; `vercel.json` de Change 011 no cambia.
- **FR-052**: `landing/cifras.json` lista cada cifra mostrada con su fuente en el repositorio.
- **FR-053**: Cubierto por Change 011 (`rodalies/config-vercel.js`, `/api` del mismo origen); sin cambios en el adaptador.
- **FR-054**: La landing enlaza la vista nacional (`/espana/`), que tiene datos reales desde Change 011, y no la vista de ensayo de GitHub Pages (`/app/`), que no tiene fuente.

## Criterios de éxito
- **SC-015**: AC-042..AC-047 pasan en evaluación independiente en CI.
- **SC-016**: Desplegado en Vercel por el propietario, la demo muestra trenes reales; comprobación manual registrada.
