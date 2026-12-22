import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, readdirSync, existsSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {createHandler,currentMetadata} from '../deployment/server.mjs';

const now=Date.parse('2026-12-18T12:30:00Z');
const pos={header:{timestamp:(now-120000)/1000},entity:[{id:'one',vehicle:{trip:{tripId:'unknown'},vehicle:{label:'123'},position:{latitude:41.4,longitude:2.1},timestamp:(now-120000)/1000}}]};
const ret={header:{timestamp:now/1000},entity:[{tripUpdate:{trip:{tripId:'unknown'},delay:300}}]};
test('AC-038 national real contract: missing delay is null; source age is unchanged',async()=>{
  const handle=createHandler(async url=>{if(url.includes('vehicle_positions_LD'))return pos;throw Error('offline');},()=>now);
  const r=await handle('estado');
  assert.equal(r.status,200);assert.equal(r.body.simulado,false);assert.equal(r.body.trenes[0].ret,null);
  assert.equal(r.body.trenes[0].ts,now-120000);
  assert.equal(r.body.fuentes.retrasos.ok,false);
});
test('AC-038 valid Renfe delay keeps sign and value',async()=>{
  const handle=createHandler(async url=>url.includes('vehicle_positions_LD')?pos:ret,()=>now);
  const {body}=await handle('estado');
  assert.equal(body.trenes[0].ret,5);assert.equal(body.fuentes.retrasos.ok,true);
});
test('AC-038 position outage: not a synthetic success',async()=>{
  const handle=createHandler(async()=>{throw Error('offline')},()=>now);
  const r=await handle('estado');
  assert.equal(r.status,502);assert.ok(!r.body.trenes);
});
test('AC-038 proxy is fixed, relay-first, direct fallback with provenance',async()=>{
  const calls=[];
  const handle=createHandler(async url=>{calls.push(url);if(url.includes('workers.dev'))throw Error('offline');return pos;},()=>now);
  const r=await handle('posiciones');
  assert.equal(r.status,200);assert.equal(r.headers['X-Data-Source'],'Renfe directo');
  assert.deepEqual(calls,['https://vialibre-rele.guidomirandamercado.workers.dev/posiciones','https://gtfsrt.renfe.com/vehicle_positions.json']);
  for(const kind of ['https://example.com','constructor','__proto__','rele/posiciones'])assert.equal((await handle(kind)).status,404);
  assert.equal((await handle('posiciones','POST')).status,405);assert.equal(calls.length,2);
});
test('AC-038 both upstream sources fail without fabricating a delay',async()=>{
  const handle=createHandler(async()=>{throw Error('offline')},()=>now);
  assert.equal((await handle('retrasos')).status,502);
});
test('FR-048 national timetable of another Madrid service date cannot supply routes',()=>{
  const sample={generatedAt:'2026-12-17T22:59:00Z',trips:{t:{x:1}}};
  assert.deepEqual(currentMetadata(now,sample).trips,{});
  assert.deepEqual(currentMetadata(now,{...sample,generatedAt:'2026-12-17T23:59:00Z'}).trips,sample.trips);
});
test('AC-037 (ampliado por 012) build contains landing and two views, no public fixtures, and exact SHA',()=>{
  const sha='abcdef0123456789abcdef0123456789abcdef01';
  execFileSync(process.execPath,['scripts/build-preview.mjs'],{env:{...process.env,VERCEL:'1',VERCEL_GIT_COMMIT_SHA:sha}});
  const read=p=>readFileSync('dist/'+p,'utf8');
  assert.equal(JSON.parse(read('version.json')).sha,sha);
  assert.match(read('index.html'),/href="\/rodalies\/"/);
  assert.match(read('index.html'),/href="\/espana\/"/);
  assert.match(read('espana/index.html'),/href="\/rodalies\/"/);
  assert.match(read('espana/index.html'),/id="nationTab" href="\/espana\/"/);
  assert.match(read('rodalies/index.html'),/href="\.\.\/espana\/"/);
  assert.match(read('rodalies/index.html'),/config-vercel\.js/);
  assert.match(read('rodalies/config-vercel.js'),/location\.origin \+ '\/api'/);
  assert.match(read('shared/app.js'),/mediana === null \? '—'/);
  assert.match(read('rodalies/adaptador.js'),/horarioValido/);
  for (const p of ['ensayo','fixtures','demo','dev-server.js','metadata.json.gz','test'])assert.equal(existsSync('dist/'+p),false);
  assert.deepEqual(readdirSync('dist').sort(),['captura-rodalies.jpg','espana','fondo-tren.jpg','index.html','rodalies','shared','version.json']);
});
