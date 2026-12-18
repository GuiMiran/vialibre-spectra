// Relé de Cloudflare Workers para los feeds GTFS-RT públicos de Renfe (CC BY 4.0).
// Sin secretos: añade una lista CORS explícita y una caché de 15 s.
const FEEDS = {
  '/posiciones': 'https://gtfsrt.renfe.com/vehicle_positions.json',
  '/retrasos': 'https://gtfsrt.renfe.com/trip_updates.json',
  '/avisos': 'https://gtfsrt.renfe.com/alerts.json'
};

const ORIGENES = new Set([
  'https://guimiran.github.io',
  'http://localhost:8080',
  'http://127.0.0.1:8080'
]);

function cabecerasCors(origen) {
  const headers = {
    'Access-Control-Allow-Methods': 'GET, OPTIONS',
    'Vary': 'Origin'
  };
  if (ORIGENES.has(origen)) headers['Access-Control-Allow-Origin'] = origen;
  return headers;
}

export default {
  async fetch(req) {
    const url = new URL(req.url);
    const cors = cabecerasCors(req.headers.get('Origin') || '');
    if (req.method === 'OPTIONS') return new Response(null, { headers: cors });

    const destino = FEEDS[url.pathname];
    if (!destino) {
      return new Response('Rutas: /posiciones /retrasos /avisos. Datos: Renfe, CC BY 4.0', {
        status: 404,
        headers: cors
      });
    }

    const respuesta = await fetch(destino, { cf: { cacheTtl: 15, cacheEverything: true } });
    if (!respuesta.ok) return new Response('Renfe respondio ' + respuesta.status, { status: 502, headers: cors });
    return new Response(respuesta.body, {
      headers: {
        ...cors,
        'Content-Type': 'application/json',
        'Cache-Control': 'public, max-age=15'
      }
    });
  }
};
