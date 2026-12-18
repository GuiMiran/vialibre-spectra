import {project} from './renfe.js';
export const RELAY='https://vialibre-rele.guidomirandamercado.workers.dev';
export const LOCAL_FEEDS=Object.freeze({
 positions:[RELAY+'/posiciones','https://gtfsrt.renfe.com/vehicle_positions.json'],
 updates:[RELAY+'/retrasos','https://gtfsrt.renfe.com/trip_updates.json']
});
const numeric=v=>v!==null&&v!==undefined&&v!==''&&Number.isFinite(Number(v));
const ms=v=>numeric(v)&&Number(v)>0?Number(v)*1000:null;
const iso=v=>v?new Date(v).toISOString():null;
const hhmm=v=>v?new Intl.DateTimeFormat('es-ES',{hour:'2-digit',minute:'2-digit',timeZone:'Europe/Madrid'}).format(new Date(v)):null;
export async function relayFirst(load,urls){
 for(const url of urls){
  try{return {data:await load(url),via:url.startsWith(RELAY)?'Relé Cloudflare':'Renfe directo'};}catch{}
 }
 throw new Error('No responde ni el relé ni Renfe');
}
export function normalizeRodalies(positions,updates,metadata,now=Date.now(),via='Relé Cloudflare',delayVia=via){
 const map=new Map((updates?.entity||[]).filter(e=>e.tripUpdate?.trip?.tripId).map(e=>[String(e.tripUpdate.trip.tripId),e.tripUpdate]));
 const trains=new Map();
 let sinPosicion=0;
 const headerTime=ms(positions.header?.timestamp), delayTime=ms(updates?.header?.timestamp);
 for(const entity of positions.entity||[]){
  const v=entity.vehicle;if(!v)continue;
  const label=String(v.vehicle?.label||v.vehicle?.id||'');
  const tripId=String(v.trip?.tripId||'');
  const line=label.match(/^(R(?:[0-9]{1,2})[A-Z]?)(?:-|$)/i)?.[1]?.toUpperCase();
  if(!line&&!tripId.startsWith('5150J'))continue;
  const p=v.position;
  if(!p||!numeric(p.latitude)||!numeric(p.longitude)||Math.abs(Number(p.latitude))>90||Math.abs(Number(p.longitude))>180){sinPosicion++;continue;}
  const update=map.get(tripId);
  if(update?.trip?.scheduleRelationship==='CANCELED')continue;
  const next=String(v.stopId||'')||null;
  const nextUpdate=update?.stopTimeUpdate?.find(s=>String(s.stopId)===next);
  const delay=numeric(update?.delay)?Number(update.delay):numeric(nextUpdate?.arrival?.delay)?Number(nextUpdate.arrival.delay):null;
  const n=label.match(/^[^-]+-([^-]+)/)?.[1]||label||tripId||String(entity.id);
  const key=(line||'Rodalies')+'-'+n;
  const [x,y]=project(Number(p.longitude),Number(p.latitude));
  const ts=ms(v.timestamp)||headerTime;
  const stopped=v.currentStatus==='STOPPED_AT'||v.currentStatus===1;
  const train={n:key,number:n,p:30,producto:line||'Rodalies',lin:line||'Sin línea',tripId,x,y,vx:0,vy:0,ts,ret:delay===null?null:Math.round(delay/60),retFecha:ms(update?.timestamp)||delayTime,ori:null,des:null,ant:stopped?next:null,sig:next,hs:hhmm(ms(nextUpdate?.arrival?.time)),lleg:null,kmh:numeric(p.speed)&&Number(p.speed)>=0?Math.round(Number(p.speed)*3.6):stopped?0:null,source:'Renfe GTFS-RT',lat:Number(p.latitude),lon:Number(p.longitude)};
  if(!trains.has(key)||(ts||0)>=(trains.get(key).ts||0))trains.set(key,train);
 }
 const trenes=[...trains.values()];
 return {simulado:false,scope:'rodalies',trenes,est:metadata.stations,incidencias:[],red:'rodalies-real-v1',generado:iso(now),flotaHora:iso(headerTime),fuentes:{renfe:{ok:true,hora:iso(headerTime),via},retrasos:{ok:!!updates,hora:iso(delayTime),via:updates?delayVia:null}},sinPosicion,sinRetraso:trenes.filter(t=>t.ret===null).length,datosAviso:updates?null:'No se dispone de actualizaciones de retrasos; solo posiciones publicadas.'};
}
