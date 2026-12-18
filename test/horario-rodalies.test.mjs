// FR-039 · Prueba del generador de horario con un GTFS sintético mínimo (node --test).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdtempSync, writeFileSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const SCRIPT = join(dirname(fileURLToPath(import.meta.url)), '..', 'ensayo', 'scripts', 'horario-rodalies.mjs');

function gtfs() {
  const d = mkdtempSync(join(tmpdir(), 'gtfs-'));
  writeFileSync(join(d, 'calendar.txt'), 'service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date   \n5151V,0,0,0,0,1,0,0,20261218,20261218   \n5152S,0,0,0,0,0,1,0,20261219,20261219\n');
  writeFileSync(join(d, 'trips.txt'), 'route_id,service_id,trip_id,trip_headsign,wheelchair_accessible,block_id,shape_id\n51T0001R1,5151V,5151V25601R1,  ,1,,51_R1\n51T0001R1,5152S,5152S25601R1,,1,,51_R1\n10T0001C1,5151V,1051V11111C1,,1,,\n');
  writeFileSync(join(d, 'stop_times.txt'), 'trip_id,arrival_time,departure_time,stop_id,stop_sequence\n5151V25601R1,13:24:00,13:24:30,79400 ,1\n5151V25601R1,25:01:00,25:01:00,79500,2\n5152S25601R1,08:00:00,08:00:00,79400,1\n1051V11111C1,09:00:00,09:00:00,10000,1\n');
  execFileSync('zip', ['-q', 'g.zip', 'calendar.txt', 'trips.txt', 'stop_times.txt'], { cwd: d });
  return d;
}

test('extrae solo los viajes de Rodalies activos en la fecha, en segundos locales', () => {
  const d = gtfs();
  execFileSync('node', [SCRIPT, join(d, 'g.zip'), '20261218', join(d, 'o.json')]);
  const o = JSON.parse(readFileSync(join(d, 'o.json'), 'utf8'));
  assert.equal(o.fecha, '20261218');
  assert.deepEqual(o.viajes, { '5151V25601R1': { 79400: 48240, 79500: 90060 } });
  assert.match(o.fuente, /CC BY 4\.0/);
});

test('falla si no hay viajes de Rodalies para la fecha', () => {
  const d = gtfs();
  const r = spawnSync('node', [SCRIPT, join(d, 'g.zip'), '20261220', join(d, 'o.json')]);
  assert.equal(r.status, 1);
});
