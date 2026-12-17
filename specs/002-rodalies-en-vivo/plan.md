# Plan de implementación: 002-rodalies-en-vivo

**Spec**: [spec.md](spec.md) · **Constitución**: v1.0.0 (sin violaciones)

## Resumen técnico
Página nueva `app/rodalies/index.html` que reutiliza `app/app.js`, `app/vigilante.js` y `app/style.css` y carga antes un **adaptador** (`app/rodalies/adaptador.js`). El adaptador intercepta `fetch('/api/base' | '/api/red' | '/api/estado')` y responde con el contrato OP-001..OP-003 construido a partir de:
- datos estáticos versionados: `app/rodalies/data/rodalies-gtfs.json` (Renfe, CC BY 4.0: 18 líneas, 205 estaciones) y `app/rodalies/data/base-cat.json` (Cataluña proyectada; límites del IGN vía `es-atlas`);
- datos vivos del relé: `/posiciones` y `/retrasos`.

Las funciones de transformación son puras y se exportan (`adaptar(posiciones, retrasos, estatico, anterior, ahora)`) para poder auditarlas y probarlas.

## Decisiones
- **D1 Proyección**: Mercator ajustada a Cataluña sobre la vista de escritorio (BR-010). Escala en unidades/km calculada en el build y guardada en `base-cat.json` (`escalaKm`).
- **D2 Producto**: código `p = 30` «Rodalies» con filtro `rod` (amplía BR-004). La app base no cambia de comportamiento con sus fixtures.
- **D3 Retraso desconocido**: nivel `desconocido` (gris) en BR-002; excluido de la lista, del total y del indicador central (BR-003, BR-009).
- **D4 Configuración**: `window.VIALIBRE_CONFIG` (ya existente en la demo) se amplía con `textos`, `umbrales` del vigilante y `atribucion`. Sin configuración, la app base se comporta igual que en las fases 1–2.
- **D5 Velocidad**: estimada en el adaptador con el estado anterior en memoria (FR-009), no en `app.js`.
- **D6 Relé**: `rele/worker.js` se versiona tal como está desplegado (27608aa2); cambios futuros del relé, con paquete propio.

## Estructura
```
app/rodalies/index.html     página Rodalies (atribución, sin banda de simulación)
app/rodalies/adaptador.js   GTFS-RT → contrato (puro + intercepción de fetch)
app/rodalies/data/*.json    extractos estáticos con su licencia
rele/worker.js              relé desplegado (CC BY 4.0, CORS, caché 15 s)
ensayo/scripts/rodalies-build.mjs  genera base-cat.json y asigna provincias
ensayo/evaluator3/          batería independiente AC-017..AC-022 + regresión
```

## Pruebas
Caja negra con Playwright: `page.route` sobre las URL del relé con GTFS-RT sintético con la forma real observada el 2026-12-17; reloj controlado. Regresión: baterías de las fases 1 y 2 sobre `app/`. La puerta `harness/check_change.py` y las tres baterías se ejecutan en CI.

## Agentes y contexto mínimo
- **Constructor**: lee spec.md, tasks.md, `.spectra/14-rodalies.md`, `ensayo/HARNESS.md` y los datos de `app/rodalies/data/`; modifica `app/`. No lee `ensayo/evaluator*`.
- **Evaluador**: lee spec.md, `.spectra/14-rodalies.md`, `ensayo/HARNESS.md` y la infraestructura de `ensayo/evaluator/`; no lee `app/`.
