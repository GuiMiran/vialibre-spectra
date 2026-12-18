# Especificación: conectividad local del relé

**Paquete**: `003-conectividad-local` · **Creado**: 2026-12-18 · **Estado**: Aprobado para implementación

## Problema

La vista Rodalies usa el relé configurado por FR-014, pero el Worker solo autoriza el origen de GitHub Pages. Al abrir la aplicación desde el servidor de desarrollo en `http://localhost:8080`, el navegador recibe datos válidos con un `Access-Control-Allow-Origin` distinto y bloquea la respuesta. Además, `app/dev-server.js` busca por defecto una carpeta `fixtures/` inexistente; los fixtures versionados están en `ensayo/fixtures`, por lo que `/api/estado` responde 500 si no se define `FIXTURES` manualmente.

## Alcance

- **US-013**: Como desarrollador quiero iniciar la aplicación con un único comando y comprobar la vista base y Rodalies desde localhost.
- **FR-015**: El servidor de desarrollo usa `ensayo/fixtures` por defecto y conserva la variable `FIXTURES` como sobrescritura.
- **FR-016**: El relé mantiene una lista explícita de orígenes permitidos que incluye GitHub Pages, `http://localhost:8080` y `http://127.0.0.1:8080`; para cualquier otro origen no emite `Access-Control-Allow-Origin`.
- **FR-017**: El servidor de desarrollo ofrece un proxy del relé bajo `/rele/{posiciones,retrasos,avisos}` y la vista Rodalies lo selecciona únicamente en localhost. La publicación continúa usando el Worker remoto.

## Aceptación

- **AC-024**: Iniciar `node app/dev-server.js` sin variables y consultar `/api/base`, `/api/red` y `/api/estado` devuelve 200.
- **AC-025**: Desde localhost, Rodalies obtiene `/posiciones` y `/retrasos` a través del proxy local sin depender de CORS del navegador.
- **AC-026**: El Worker devuelve el origen solicitado solo si está permitido y no devuelve una cabecera CORS para orígenes ajenos.
- **AC-027**: Fuera de localhost, la URL predeterminada del relé sigue siendo `https://vialibre-rele.guidomirandamercado.workers.dev`.

## Fuera de alcance

Desplegar el Worker, modificar los feeds de Renfe, introducir secretos o cambiar la transformación GTFS-RT.
