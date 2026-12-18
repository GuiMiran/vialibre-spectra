# Plan 011
1. Preservar main y despliegues Vercel existentes; inventariar fuentes, identificadores y diferencias.
2. Incorporar el frontend nacional y normalizador de la revisión recuperada 446077300994a4e7f379d5089573da83eb72f6ff, solo código/recursos necesarios; no copiar infraestructura Sites ni datos de prueba al output público.
3. Build estático controlado, empaquetando la vista Rodalies de app/rodalies y sus dependencias sin modificar el adaptador de 010. Configurar proxy same-origin en el empaquetado.
4. Función API de rutas fijas: Renfe LD y relé Rodalies, sin fallback sintético; validar errores, usuarios sin datos, SHA y build. Añadir trazas y documentar evidencia local no independiente.
5. PR borrador, ejecutar CI; QA independiente y preview solo tras revisión y autorización de conexión Git. No merge ni producción.
6. Aclaración de revisión: resolver la parada antes de consultar la actualización y validar el itinerario; habilitar selección accesible y reintentar la cartografía. Implementar tras confirmar esta aclaración y actualizar la capa 16. Pruebas constructor y revisión independiente para el nuevo SHA.