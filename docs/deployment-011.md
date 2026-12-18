# Candidato único Vercel — Change 011

Estado: candidato de PR, no publicado. Repositorio canónico propuesto: GuiMiran/vialibre-spectra.
El proyecto Vercel existente es guidosof/via-libre. No crear otro proyecto.

## Inventario y recuperación
| Artefacto | Procedencia |
|---|---|
| Rodalies | main, bb0f8c2d83054c9d7d79a951caa24e54acd7690f (paquete 010; horario y rutas) |
| Nacional | fuente propia de ChatGPT Sites, revisión 446077300994a4e7f379d5089573da83eb72f6ff; se recuperan HTML, CSS, JS, normalizadores, cartografía y metadatos Renfe; sin runtime Sites, archivos de lanzamiento ni fuentes tipográficas sin licencia acompañante |
| Vercel producción existente | [despliegue preservado](https://vercel.com/guidosof/via-libre/8Vq5xErvsE9PYH7adatphLTMoJyq), dominio https://via-libre-rho.vercel.app/, SHA declarado d2ad3df94964edc4f2648539e280442f74a6caa0 |
| Vercel preview existente | [despliegue preservado](https://vercel.com/guidosof/via-libre/3JPo1pRX9GzUaTAMAUYUsZgGcvuw), SHA declarado d0b1e2e5f829de195b59437a1a3375738df86ddf |

Los dos SHA declarados por Vercel no se localizaron en vialibre-spectra por API. Son datos de version.json, no certificación del fuente. Vercel no tiene integración Git configurada; los despliegues fueron CLI. No se afirma que la copia de Sites sea idéntica a ninguno de ellos. Preservar los deployments y sus aliases; no eliminar ni promover hasta validar. Para recuperar el fuente completo de los CLI se requiere el checkout original, no solo el artefacto publicado.

## Construcción
Node 22, sin dependencias de runtime adicionales:
```sh
npm run test:release
node scripts/build-preview.mjs
```
El output dist contiene dos vistas y assets explícitamente permitidos; no incluye ensayo, fixtures ni servidor local. /rodalies/ utiliza la lógica original del paquete 010 con proxy same-origin. El enlace histórico /?scope=rodalies redirige por JS a /rodalies/. Las vistas GitHub Pages originales permanecen en app/.

El proxy consulta relé Cloudflare fijo primero; Renfe directo si falla. No modifica CORS del Worker. En nacional se usan feeds LD directos. El archivo de horario nacional recuperado fue generado el 05-11-2026; no se usan sus viajes para clasificar o calcular horarios de otro día. La cartografía y estaciones se mantienen. El horario diario de Rodalies conserva el mecanismo del paquete 010. Los avisos GTFS-RT tienen endpoint pero no se integran visualmente; no se representa falta de incidencias como ausencia real.

## Promoción y rollback
1. PR borrador: validar checks existentes SPECTRA y nuevo job Build y contratos reales. La evaluación independiente pendiente corresponde a vialibre-qa/SoQATest y a los evaluadores de main. No usar tests locales como evidencia independiente.
2. Autorización del propietario para conectar el proyecto Vercel existente al repo; limitar integración a este repositorio. Antes de conexión comprobar que no promueva main sin revisión (si no puede garantizarse, mantener conexión pendiente).
3. Generar PREVIEW aislada desde SHA aprobado. Verificar /version.json contra SHA; smoke / y /rodalies/ con feed real, retrasos estimados conocidos/desconocidos, timestamps, caída y navegación. Inspeccionar rutas/API y ausencia de mocks.
4. Revisión humana y merge a main; promoción explícita después de la validación del build exacto. No habilitar producción automática antes de acordar el gate.
5. Si falla la promoción, revertir alias al despliegue de producción previo identificado arriba. Mantener el código y evidencias del incidente.

No se ha hecho merge, conexión Git, cambio de Cloudflare ni despliegue en este Change durante su preparación.
