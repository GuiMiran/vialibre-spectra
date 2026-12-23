import test from 'node:test';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {readFileSync, readdirSync, existsSync} from 'node:fs';
import {gzipSync} from 'node:zlib';
import {createHandler, dailyMetadata} from '../deployment/server.mjs';
import {FEEDS, correctHeader, createFeedLoader} from '../deployment/live/lib/renfe.js';
import {HORARIO_URL, createHorarioLoader, horarioVigente} from '../deployment/live/lib/horario.js';

const winter = Date.parse('2026-12-23T11:18:00Z'), summer = Date.parse('2026-07-10T11:18:00Z');
const feed = (now, lag) => ({header: {timestamp: String(now / 1000 - lag)}, entity: []});
const ts = (now, lag, lm = new Date(now).toUTCString()) => Number(correctHeader(feed(now, lag), lm).header.timestamp) - now / 1000;

test('AC-048 corrige 1 h en invierno y 2 h en verano y conserva la hora original', () => {
  assert.equal(ts(winter, 3601), -1);
  assert.equal(ts(summer, 7200), 0);
  assert.equal(correctHeader(feed(winter, 3600), new Date(winter).toUTCString()).header.publishedTimestamp, winter / 1000 - 3600);
});
test('AC-049 no corrige otros desfases, márgenes superados ni respuestas sin Last-Modified', () => {
  for (const lag of [0, 1800, 3600 - 61, 3600 + 181, 7200]) assert.equal(ts(winter, lag), 0 - lag);
  assert.equal(ts(summer, 3600), -3600);
  assert.equal(ts(winter, 3600, null), -3600);
  assert.equal(ts(winter, 3600, 'no es fecha'), -3600);
  assert.equal(ts(winter, 3600 - 60), 60); assert.equal(ts(winter, 3600 + 180), -180);
});
test('FR-055 el cargador corrige solo el feed de posiciones LD', async () => {
  const load = createFeedLoader(async () => ({ok: true, headers: new Headers({'last-modified': new Date(winter).toUTCString()}), json: async () => feed(winter, 3600)}), () => winter);
  assert.equal(Number((await load(FEEDS.positions)).header.timestamp), winter / 1000);
  assert.equal((await load(FEEDS.updates)).header.publishedTimestamp, undefined);
});

const horario = {fecha: '20261223', generatedAt: '2026-12-23T03:00:00Z', stations: {nueva: {n: 'Nueva', lat: 40, lon: -3}},
  trips: {t: {n: '01001', product: 'AVE Euromed', stops: [['17000', '8:00:00'], ['nueva', '14:00:00']], accessible: false}, u: {n: '18001', product: 'Regional', stops: [['nueva', '9:00:00']], accessible: false}}};
const pos = {header: {timestamp: winter / 1000}, entity: ['t', 'u', 'x'].map(id => ({id, vehicle: {trip: {tripId: id}, vehicle: {label: id}, position: {latitude: 40, longitude: -3}, stopId: 'nueva'}}))};
const estado = loadHorario => createHandler(async url => { if (url === FEEDS.positions) return pos; throw Error('offline'); }, () => winter, loadHorario)('estado');

test('AC-050 el horario del día aporta producto, itinerario y estaciones nuevas', async () => {
  const {body} = await estado(async () => horario);
  const [t, u, x] = body.trenes;
  assert.deepEqual([t.p, t.ori, t.des, t.lleg], [10, '17000', 'nueva', '14:00']);
  assert.equal(u.p, 18); assert.equal(x.p, 0); assert.equal(x.ori, null);
  assert.equal(body.horarioFecha, '20261223');
  assert.match(body.cartografiaFecha, /^2026-11-05T/);   // BR-040: la cartografía conserva su propia fecha
  assert.ok(Number.isFinite(body.est.nueva.x)); assert.ok(body.est['17000'].prov);
});
test('AC-051 horario caído, de otra fecha o malformado: posiciones sin clasificar y sin error', async () => {
  for (const h of [async () => { throw Error('offline'); }, async () => null, async () => ({...horario, fecha: '20261222'}), async () => ({fecha: '20261223'})]) {
    const r = await estado(h);
    assert.equal(r.status, 200); assert.equal(r.body.trenes.length, 3); assert.equal(r.body.horarioFecha, null);
    assert.ok(r.body.trenes.every(t => t.p === 0 && t.ori === null));
  }
});
test('AC-051 un horario del día con viajes o estaciones malformados no tumba el estado', async () => {
  const mal = [{trips: {t: {stops: 'incorrecto'}}}, {trips: {t: null}}, {trips: {t: {stops: [['a', 5]]}}},
    {stations: {z: null}}, {stations: {z: {n: 'Z', lat: 'x', lon: 1}}}];
  for (const m of mal) {
    const r = await estado(async () => ({...horario, ...m}));
    assert.equal(r.status, 200, JSON.stringify(m)); assert.equal(r.body.trenes.length, 3); assert.equal(r.body.horarioFecha, null);
  }
  let bien = true, now = winter;
  const load = createHorarioLoader(async () => ({ok: true, arrayBuffer: async () => gzipSync(JSON.stringify(bien ? horario : {...horario, stations: {z: null}}))}), () => now);
  await load(); bien = false; now += 3600000;
  assert.deepEqual((await load()).stations, horario.stations);
});
test('FR-057 la víspera vale solo antes de las 06:00 de Madrid', () => {
  assert.equal(horarioVigente({...horario, fecha: '20261222'}, Date.parse('2026-12-23T04:59:00Z')), true);
  assert.equal(horarioVigente({...horario, fecha: '20261222'}, Date.parse('2026-12-23T05:00:00Z')), false);
  assert.equal(horarioVigente({...horario, fecha: '20261221'}, Date.parse('2026-12-23T01:00:00Z')), false);
  assert.equal(dailyMetadata(winter, null).horarioFecha, null);
});
test('FR-057 URL fija, reutilización de 1 h y reintento al minuto tras un fallo', async () => {
  let now = winter, calls = 0, ok = true;
  const load = createHorarioLoader(async url => { calls++; assert.equal(url, HORARIO_URL); return {ok, status: 503, arrayBuffer: async () => gzipSync(JSON.stringify(horario))}; }, () => now);
  assert.equal((await Promise.all([load(), load()]))[1].fecha, '20261223'); assert.equal(calls, 1);
  now += 3599999; await load(); assert.equal(calls, 1);
  now += 1; ok = false; assert.equal((await load()).fecha, '20261223'); assert.equal(calls, 2);
  now += 60000; await load(); assert.equal(calls, 3);
});

test('AC-052 las cifras contables de la landing coinciden con el repositorio', () => {
  const read = p => readFileSync(p, 'utf8');
  const dirs = (p, re) => readdirSync(p, {withFileTypes: true}).filter(d => d.isDirectory() && re.test(d.name)).map(d => d.name);
  const specs = dirs('specs', /^\d{3}-/).filter(d => existsSync(`specs/${d}/spec.md`));
  const capas = readdirSync('.spectra').filter(f => f.endsWith('.md'));
  const textos = [...capas.map(f => '.spectra/' + f), ...specs.map(d => `specs/${d}/spec.md`)].map(read).join('\n');
  // Baterías versionadas: así una carpeta local sin confirmar no altera la cifra.
  const baterias = new Set(execFileSync('git', ['ls-files', 'ensayo'], {encoding: 'utf8'}).split('\n').map(p => p.match(/^ensayo\/(evaluator\d*)\//)?.[1]).filter(Boolean));
  const real = {capas: capas.length, paquetes: specs.length, criterios: new Set(textos.match(/\bAC-\d{3}\b/g)).size, baterias: baterias.size,
    lineas: Object.keys(JSON.parse(read('app/rodalies/data/base-cat.json')).lineas).length};
  const {cifras} = JSON.parse(read('landing/cifras.json')), html = read('landing/index.html');
  // Observada y de regla: se leen de su fuente documentada.
  real.trenes = Number(read(cifras.trenes.fuente).match(/\d+ de (\d+) trenes tienen retraso/)[1]);
  real.refresco = Number(read(cifras.refresco.fuente).match(/BR-005: Consultar el estado al arrancar, cada (\d+) s/)[1]);
  assert.match(read('app/app.js'), new RegExp(`INTERVALO_MS = ${real.refresco}000;`));
  assert.deepEqual(Object.keys(cifras).sort(), Object.keys(real).sort());
  for (const [k, n] of Object.entries(real)) assert.equal(cifras[k].valor, n, k);
  const publicadas = [...html.matchAll(/data-cifra="(\w+)">(\d+)</g)];
  assert.equal(publicadas.length, html.match(/data-cifra="/g).length);
  for (const [, k, n] of publicadas) assert.equal(cifras[k].valor, Number(n), k);
});
