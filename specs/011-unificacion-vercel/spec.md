# Change 011 — Producto único Vía libre en Vercel
**Estado**: Borrador para revisión · **Fecha**: 2026-12-18
**Base**: main bb0f8c2d83054c9d7d79a951caa24e54acd7690f

## Alcance
Consolidar las dos aportaciones propias del proyecto en un candidato reproducible: raíz nacional de la versión recuperada de ChatGPT y /rodalies/ del paquete 010 existente, con navegación mutua. Mantener el código y los evaluadores de main. No ejecutar merge ni modificar Vercel/Cloudflare sin revisión.

## Requisitos
- FR-046: Build Vercel desde Git, sin fixtures accesibles por la raíz pública; / muestra observaciones AV/LD/MD reales y /rodalies/ conserva mapa, rutas, horario y vigilancia de 010. Se conserva el enlace histórico /?scope=rodalies como acceso a Rodalies.
- FR-047: Proxy same-origin con rutas fijas de posiciones, retrasos y avisos para el relé existente; fallback a Renfe directo si el relé no responde. No URL arbitraria ni nuevos secretos.
- FR-048: Mostrar fuentes, antigüedad y desconocidos sin datos simulados ni confundir nulo con cero. Para nacional, no presentar incidencias no integradas como ausencia de incidencias. Aplican INV-011, INV-013, INV-014.
- FR-049: Publicar version.json con SHA de Git de build (sin inventar SHA); distinguir build local sin Git. Documentar retornos a los despliegues actuales mediante sus IDs y los SHA declarados no encontrados en GitHub. No afirmar haber recuperado el fuente de Vercel.
- FR-050: Mantener atribución Renfe y límites del producto informativo; QA independiente en vialibre-qa y gate SPECTRA existente, sin debilitar CI.
## Aceptación
- AC-037: build limpio, raíz y /rodalies/ navegables; archivos de ensayo no publicados; version.json informa SHA correcto.
- AC-038: fallo de fuente de posiciones produce error explícito; fallo de retrasos deja desconocidos; proxy rechaza rutas ajenas, y el horario de 010 no se modifica.
- AC-039: comprobar manualmente ambas vistas en preview con feeds reales, frescura, fuente, navegación, estimación y datos faltantes; verificar commit SHA contra version.json y contrastar CI.

### Aclaración de revisión del candidato (AC-037 / AC-038)
- Nacional: resolver primero la parada indicada por el vehículo, o la primera parada publicada en la actualización si el vehículo no la indica. Usar esa misma parada para contrastar el itinerario y localizar su actualización. Sin coincidencia, la hora y el retraso específicos de parada quedan desconocidos; un retraso publicado a nivel de viaje sigue siendo válido.
- Nacional: todo marcador visible debe ser operable con teclado (Enter/Espacio) y tener nombre accesible, incluso sin retraso conocido. El foco debe seguir siendo visible tras la actualización.
- Nacional: si la cartografía base falla, reintentar en la siguiente actualización programada sin duplicar la capa y sin impedir mostrar datos de trenes. No confirmar una base inválida o parcialmente pintada.

## Fuera de alcance
Merge, despliegue productivo, cambios en cuentas, seguridad operativa ferroviaria, predicción de accidentes, integrar visualización de alertas oficiales.