// FR-056 · Prueba del generador del horario nacional con un GTFS sintético mínimo.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {execFileSync, spawnSync} from 'node:child_process';
import {mkdtempSync, readFileSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {crc32, gunzipSync} from 'node:zlib';

const SCRIPT = fileURLToPath(new URL('../ensayo/scripts/horario-nacional.mjs', import.meta.url));
const FILES = {
  'calendar.txt': 'service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date   \nhoy,1,1,1,1,1,1,1,20261223,20261223\nayer,1,1,1,1,1,1,1,20261222,20261222\nantes,1,1,1,1,1,1,1,20261221,20261221\nbaja,1,1,1,1,1,1,1,20261223,20261223\n',
  'calendar_dates.txt': 'service_id,date,exception_type\nbaja,20261223,2\n',
  'routes.txt': 'route_id,agency_id,route_short_name\nr,1071,"AVE"   \n',
  'trips.txt': 'route_id,service_id,trip_id,trip_headsign,trip_short_name,direction_id,block_id,shape_id,wheelchair_accessible\nr,hoy,T1,"Madrid, ""Chamartín""",00100,,,,1\nr,ayer,T2,,00200,,,,\nr,antes,T3,,00300,,,,\nr,baja,T4,,00400,,,,\n',
  'stop_times.txt': 'trip_id,arrival_time,departure_time,stop_id,stop_sequence\nT1,25:10:00,25:10:00,b,10\nT1,8:30:00,8:30:00,a,2\nT2,9:00:00,9:00:00,a,1\nT3,9:00:00,9:00:00,a,1\nT4,9:00:00,9:00:00,a,1\n',
  'stops.txt': 'stop_id,stop_code,stop_name,stop_desc,stop_lat,stop_lon\na,,Origen,,40.5,-3.6\nb,,"Destino, Centro",,41.4,2.1\nc,,Sin uso,,1,1\n'
};
// ZIP sin comprimir: la prueba no depende de tener instalado el comando zip.
function zip(files) {
  const locales = [], central = [];
  let pos = 0;
  for (const [f, t] of Object.entries(files)) {
    const nombre = Buffer.from(f), datos = Buffer.from(t), comun = Buffer.alloc(26);
    comun.writeUInt16LE(20, 0); comun.writeUInt16LE(0x21, 8);
    comun.writeUInt32LE(crc32(datos), 10); comun.writeUInt32LE(datos.length, 14); comun.writeUInt32LE(datos.length, 18); comun.writeUInt16LE(nombre.length, 22);
    const fin = Buffer.alloc(14); fin.writeUInt32LE(pos, 10);
    const local = Buffer.concat([Buffer.from('PK\x03\x04'), comun, nombre, datos]);
    central.push(Buffer.concat([Buffer.from('PK\x01\x02\x14\x00'), comun, fin, nombre]));
    locales.push(local); pos += local.length;
  }
  const dir = Buffer.concat(central), cierre = Buffer.alloc(18);
  cierre.writeUInt16LE(central.length, 4); cierre.writeUInt16LE(central.length, 6); cierre.writeUInt32LE(dir.length, 8); cierre.writeUInt32LE(pos, 12);
  return Buffer.concat([...locales, dir, Buffer.from('PK\x05\x06'), cierre]);
}
function gtfs(files = FILES) {
  const d = mkdtempSync(join(tmpdir(), 'gtfs-ld-'));
  writeFileSync(join(d, 'g.zip'), zip(files));
  return d;
}
test('FR-056 viajes de la fecha y la víspera, paradas ordenadas y bajas excluidas', () => {
  const d = gtfs();
  execFileSync(process.execPath, [SCRIPT, join(d, 'g.zip'), '20261223', join(d, 'o.gz')]);
  const o = JSON.parse(gunzipSync(readFileSync(join(d, 'o.gz'))));
  assert.equal(o.fecha, '20261223');
  assert.deepEqual(Object.keys(o.trips).sort(), ['T1', 'T2']);
  assert.deepEqual(o.trips.T1, {n: '00100', product: 'AVE', stops: [['a', '8:30:00'], ['b', '25:10:00']], accessible: true});
  assert.deepEqual(Object.keys(o.stations).sort(), ['a', 'b']);
  assert.deepEqual(o.stations.b, {n: 'Destino, Centro', lat: 41.4, lon: 2.1});
  assert.match(o.fuente, /CC BY 4\.0/);
});
test('FR-056 falla si no hay viajes para la fecha', () => {
  const d = gtfs();
  assert.equal(spawnSync(process.execPath, [SCRIPT, join(d, 'g.zip'), '20270115', join(d, 'o.gz')]).status, 1);
});
const generar = (files, fecha = '20261223') => {
  const d = gtfs(files), r = spawnSync(process.execPath, [SCRIPT, join(d, 'g.zip'), fecha, join(d, 'o.gz')]);
  return {status: r.status, o: r.status === 0 ? JSON.parse(gunzipSync(readFileSync(join(d, 'o.gz')))) : null};
};
test('FR-056 GTFS con un solo fichero de calendario, y sin ninguno', () => {
  const {'calendar.txt': cal, 'calendar_dates.txt': exc, ...resto} = FILES;
  assert.deepEqual(Object.keys(generar({...resto, 'calendar.txt': cal}).o.trips).sort(), ['T1', 'T2', 'T4']);
  assert.deepEqual(Object.keys(generar({...resto, 'calendar_dates.txt': 'service_id,date,exception_type\nhoy,20261223,1\n'}).o.trips), ['T1']);
  assert.equal(generar(resto).status, 1);
  const {'stops.txt': _, ...sinParadas} = FILES;
  assert.equal(generar(sinParadas).status, 1);
});
test('FR-056 campo entrecomillado con salto de línea; comillas sin cerrar es un error', () => {
  const stops = FILES['stops.txt'];
  const {o} = generar({...FILES, 'stops.txt': stops.replace('a,,Origen,,', 'a,,Origen,"Acceso\nnorte",')});
  assert.deepEqual(o.stations.a, {n: 'Origen', lat: 40.5, lon: -3.6}); assert.ok(o.stations.b);
  assert.equal(generar({...FILES, 'stops.txt': stops.replace('a,,Origen', 'a,,"Origen')}).status, 1);
});
