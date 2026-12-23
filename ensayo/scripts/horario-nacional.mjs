// FR-056 · Genera horario-nacional.json.gz para una fecha de servicio a partir del GTFS
// AV/LD/MD de Renfe Data (CC BY 4.0). Sin dependencias: usa `unzip -p` del sistema.
// Uso: node horario-nacional.mjs <google_transit.zip> <AAAAMMDD> <salida.json.gz>
import {spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {createInterface} from 'node:readline';
import {readFileSync, writeFileSync} from 'node:fs';
import {gzipSync} from 'node:zlib';

const [, , zip, fecha, salida] = process.argv;
if (!zip || !/^\d{8}$/.test(fecha || '') || !salida) {
  console.error('uso: node horario-nacional.mjs <zip> <AAAAMMDD> <salida.json.gz>');
  process.exit(2);
}

// Llama a cada(fila) con un objeto {columna: valor} por registro. Un fichero opcional puede no estar en el ZIP.
function recorrer(nombre, cada, opcional = false) {
  return new Promise((resolve, reject) => {
    const p = spawn('unzip', ['-p', zip, nombre]);
    const rl = createInterface({input: p.stdout, crlfDelay: Infinity});
    let cab = null, abierto = '';
    rl.on('line', parte => {
      // Un campo entrecomillado puede contener saltos de línea: se acumula hasta cerrar las comillas.
      const l = abierto + parte;
      if ((l.split('"').length - 1) % 2) { abierto = l + '\n'; return; }
      abierto = '';
      if (!l.trim()) return;
      const v = [];
      let campo = '', entreComillas = false;
      const linea = l.replace(/^\ufeff/, '');
      for (let i = 0; i < linea.length; i++) {
        const c = linea[i];
        if (c === '"') {
          if (entreComillas && linea[i + 1] === '"') { campo += '"'; i++; }
          else entreComillas = !entreComillas;
        } else if (c === ',' && !entreComillas) { v.push(campo.trim()); campo = ''; }
        else campo += c;
      }
      v.push(campo.trim());
      if (!cab) { cab = v; return; }
      cada(Object.fromEntries(cab.map((k, i) => [k, v[i] ?? ''])));
    });
    let code = null, leido = false;
    const fin = () => { 
      if (code === null || !leido) return;
      if (code === 11 && opcional) return resolve();   // 11: el ZIP no contiene ese fichero
      code === 0 && cab && !abierto ? resolve() : reject(new Error(`${nombre}: unzip ${code}${abierto ? ', comillas sin cerrar' : ''}`));
    };
    rl.on('close', () => { leido = true; fin(); });
    p.on('close', c => { code = c; fin(); });
    p.on('error', reject);
  });
}

const DIAS = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'];
const utc = Date.UTC(+fecha.slice(0, 4), +fecha.slice(4, 6) - 1, +fecha.slice(6, 8));
// La víspera incluye los trenes que siguen circulando pasada la medianoche (BR-043).
const jornadas = [0, 1].map(n => {
  const d = new Date(utc - n * 86400000);
  return {id: d.toISOString().slice(0, 10).replaceAll('-', ''), dia: DIAS[d.getUTCDay()], servicios: new Set()};
});
// GTFS admite calendar.txt, calendar_dates.txt o ambos; sin ninguno no hay viajes y el generador falla.
await recorrer('calendar.txt', f => {
  for (const j of jornadas) if (f[j.dia] === '1' && f.start_date <= j.id && j.id <= f.end_date) j.servicios.add(f.service_id);
}, true);
await recorrer('calendar_dates.txt', f => {
  const j = jornadas.find(x => x.id === f.date);
  if (j) f.exception_type === '1' ? j.servicios.add(f.service_id) : j.servicios.delete(f.service_id);
}, true);

const productos = {};
await recorrer('routes.txt', f => { productos[f.route_id] = f.route_short_name; });
const trips = {};
await recorrer('trips.txt', f => {
  if (jornadas.some(j => j.servicios.has(f.service_id))) {
    trips[f.trip_id] = {n: f.trip_short_name, product: productos[f.route_id] || null, stops: [], accessible: f.wheelchair_accessible === '1'};
  }
});
await recorrer('stop_times.txt', f => {
  trips[f.trip_id]?.stops.push([f.stop_id, f.arrival_time || f.departure_time, Number(f.stop_sequence)]);
});
const usadas = new Set();
for (const [id, t] of Object.entries(trips)) {
  if (!t.stops.length) { delete trips[id]; continue; }
  t.stops = t.stops.sort((a, b) => a[2] - b[2]).map(([s, h]) => { usadas.add(s); return [s, h]; });
}
const stations = {};
await recorrer('stops.txt', f => {
  const lat = Number(f.stop_lat), lon = Number(f.stop_lon);
  if (usadas.has(f.stop_id) && f.stop_lat && f.stop_lon && Number.isFinite(lat) && Number.isFinite(lon)) stations[f.stop_id] = {n: f.stop_name, lat, lon};
});

const total = Object.keys(trips).length;
if (!total) { console.error('sin viajes nacionales para la fecha'); process.exit(1); }
const json = JSON.stringify({
  fecha, generatedAt: new Date().toISOString(),
  gtfsSha256: createHash('sha256').update(readFileSync(zip)).digest('hex'),
  fuente: 'Renfe Data · Horarios AV/LD/MD (GTFS) · CC BY 4.0 · https://data.renfe.com/dataset/horarios-de-alta-velocidad-larga-distancia-y-media-distancia',
  stations, trips
});
const gz = gzipSync(json, {level: 9});
writeFileSync(salida, gz);
console.log(`horario nacional ${fecha}: viajes=${total} estaciones=${usadas.size} bytes=${gz.length}`);
