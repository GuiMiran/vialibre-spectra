# Plan: conectividad local del relé

## Diseño

1. Corregir el valor predeterminado de `FIXTURES` en `app/dev-server.js`.
2. Añadir al servidor de desarrollo un proxy limitado a las tres rutas conocidas del Worker. No se aceptan destinos arbitrarios.
3. Seleccionar ese proxy en `app/rodalies/adaptador.js` solo para `localhost` y `127.0.0.1`.
4. Corregir `rele/worker.js` para aplicar una lista CORS exacta y omitir la cabecera en orígenes no autorizados.
5. Añadir comprobaciones automatizadas del Worker y del servidor local sin leer ni modificar los evaluadores independientes.

## Riesgos y límites

- El proxy es solo infraestructura de desarrollo y no se publica con la app estática.
- El Worker remoto seguirá con su versión actual hasta que el propietario lo despliegue.
- Los fallos del upstream se traducen a 502 sin inventar datos.
