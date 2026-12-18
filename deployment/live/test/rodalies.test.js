import {test} from 'node:test';
import assert from 'node:assert/strict';
import {normalizeRodalies,relayFirst,LOCAL_FEEDS} from '../lib/rodalies.js';
const now=1800000000000;
const pos={header:{timestamp:now/1000-10},entity:[
{id:'a',vehicle:{trip:{tripId:'5150J123'},vehicle:{label:'R1-123-PLATF.(2)'},position:{latitude:41.4,longitude:2.1},timestamp:now/1000-20,stopId:'A'}},
{id:'b',vehicle:{trip:{tripId:'1000J123'},vehicle:{label:'C1-123'},position:{latitude:40,longitude:-3}}},
{id:'c',vehicle:{trip:{tripId:'5150J456'},vehicle:{label:'R4-456'}}}]};
const updates={header:{timestamp:now/1000},entity:[{tripUpdate:{trip:{tripId:'5150J123'},delay:120,stopTimeUpdate:[{stopId:'A',arrival:{time:now/1000+60}}]}}]};
test('Rodalies keeps only real valid observed positions and joins by trip ID',()=>{
 const s=normalizeRodalies(pos,updates,{stations:{}},now);
 assert.equal(s.simulado,false);assert.equal(s.trenes.length,1);assert.equal(s.sinPosicion,1);
 assert.equal(s.trenes[0].lin,'R1');assert.equal(s.trenes[0].ret,2);assert.equal(s.trenes[0].ts,now-20000);
 assert.equal(s.trenes[0].des,null);assert.deepEqual([s.trenes[0].vx,s.trenes[0].vy],[0,0]);
});
test('missing delays remain unknown and relay failure does not fabricate data',async()=>{
 const s=normalizeRodalies(pos,null,{stations:{}},now);
 assert.equal(s.trenes[0].ret,null);assert.equal(s.fuentes.retrasos.ok,false);
 const calls=[];const r=await relayFirst(async u=>{calls.push(u);if(calls.length===1)throw Error('offline');return pos},LOCAL_FEEDS.positions);
 assert.equal(r.via,'Renfe directo');assert.equal(calls.length,2);
 await assert.rejects(relayFirst(async()=>{throw Error('offline')},LOCAL_FEEDS.positions));
});
