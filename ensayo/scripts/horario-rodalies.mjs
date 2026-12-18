// FR-039 · Genera horario-rodalies.json para una fecha de servicio a partir del GTFS
// «Horarios cercanías» de Renfe (CC BY 4.0). Sin dependencias: usa `unzip -p` del sistema.
// Uso: node horario-rodalies.mjs <fomento_transit.zip> <AAAAMMDD> <salida.json>
import { spawn } from 'node:child_process';
import { createInterface } from 'node:readline';
import { writeFileSync } from 'node:fs';

const [, , zip, fecha, salida] = process.argv;
if (!zip || !/^\d{8}$/.test(fecha || '') || !salida) {
  console.error('uso: node horario-rodalies.mjs <zip> <AAAAMMDD> <salida.json>');
  process.exit(2);
}

// Recorre un fichero del zip línea a línea; llama a cada(campos, cabecera)
function recorrer(nombre, cada, opcional = false) {
  return new Promise((resolve, reject) => {
    const p = spawn('unzip', ['-p', zip, nombre]);
    const rl = createInterface({ input: p.stdout, crlfDelay: Infinity });
    let cab = null, lineas = 0;
    rl.on('line', (l) => {
      if (cab === null) { cab = l.replace(/^\ufeff/, '').split(',').map((s) => s.trim()); return; }
      if (!l.trim()) return;
      lineas++;
      cada(l.split(',').map((s) => s.trim()), cab);
    });
    p.on('close', (code) => (code === 0 || (opcional && lineas === 0) ? resolve(lineas) : reject(new Error(`${nombre}: unzip ${code}`))));
    p.on('error', reject);
  });
}
const col = (cab, k) => { const i = cab.indexOf(k); if (i < 0) throw new Error('falta columna ' + k); return i; };

const dias = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'];
const d = new Date(Date.UTC(+fecha.slice(0, 4), +fecha.slice(4, 6) - 1, +fecha.slice(6, 8)));
const diaSemana = dias[d.getUTCDay()];

// 1. Servicios activos en la fecha (calendar.txt y, si existe, calendar_dates.txt)
const servicios = new Set();
await recorrer('calendar.txt', (v, c) => {
  if (v[col(c, diaSemana)] === '1' && v[col(c, 'start_date')] <= fecha && fecha <= v[col(c, 'end_date')]) servicios.add(v[col(c, 'service_id')]);
});
await recorrer('calendar_dates.txt', (v, c) => {
  if (v[col(c, 'date')] !== fecha) return;
  if (v[col(c, 'exception_type')] === '1') servicios.add(v[col(c, 'service_id')]);
  else servicios.delete(v[col(c, 'service_id')]);
}, true).catch(() => 0);

// 2. Viajes de Rodalies (rutas 51T*) con servicio activo
const viajes = {};
await recorrer('trips.txt', (v, c) => {
  if (v[col(c, 'route_id')].startsWith('51T') && servicios.has(v[col(c, 'service_id')])) viajes[v[col(c, 'trip_id')]] = {};
});

// 3. Llegadas programadas en segundos desde la medianoche local
let filas = 0;
await recorrer('stop_times.txt', (v, c) => {
  const t = viajes[v[col(c, 'trip_id')]];
  if (!t) return;
  const [h, m, s] = (v[col(c, 'arrival_time')] || v[col(c, 'departure_time')]).split(':').map(Number);
  if ([h, m, s].some((x) => !Number.isFinite(x))) return;
  t[v[col(c, 'stop_id')]] = h * 3600 + m * 60 + s;
  filas++;
});
for (const k of Object.keys(viajes)) if (!Object.keys(viajes[k]).length) delete viajes[k];

const out = {
  fecha,
  generado: new Date().toISOString(),
  fuente: 'Renfe Data · Horarios cercanías (GTFS) · CC BY 4.0 · https://data.renfe.com/dataset/horarios-cercanias',
  viajes,
};
const json = JSON.stringify(out);
writeFileSync(salida, json);
console.log(`horario ${fecha}: servicios=${servicios.size} viajes=${Object.keys(viajes).length} paradas=${filas} bytes=${json.length}`);
if (!Object.keys(viajes).length) { console.error('sin viajes de Rodalies para la fecha'); process.exit(1); }
