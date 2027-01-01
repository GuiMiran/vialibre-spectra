# Tareas: URL canónica

## Preparación
- [ ] T001 Confirmar este paquete antes de implementación en `specs/015-url-canonica/`.

## US1 — Entrada pública
- [ ] T002 [P] [US1] Distinguir enlaces de producción, referencia y evaluación en `README.md`.

## US2 — Vistas históricas
- [ ] T003 [US2] Añadir cobertura de constructor para enlaces y separación del build en `test/url-canonica.test.mjs`.
- [ ] T004 [US2] Añadir aviso accesible y adaptable en `app/index.html`, `app/rodalies/index.html` y `app/style.css`.
- [ ] T005 [US2] Excluir el aviso histórico del artefacto Rodalies en `scripts/build-preview.mjs`.

## Comprobación y trazabilidad
- [ ] T006 Ejecutar pruebas existentes y verificar visualmente ambas vistas en dos tamaños; registrar límites en `specs/015-url-canonica/evidence.md`.
- [ ] T007 Registrar cambios y dudas en `app/TRAZA.md` y `app/DUDAS.md`.
- [ ] T008 Ejecutar `harness/check_change.py` sobre el rango exacto; mantener pendiente la aceptación independiente y promoción en `specs/015-url-canonica/evidence.md`.

T002 y T003 pueden avanzar en paralelo después de T001; T004 y T005 siguen a T003; T006–T008 siguen a la implementación. MVP: US1 y US2 juntos conservan la distinción de versiones.
