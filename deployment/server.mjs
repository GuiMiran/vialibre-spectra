import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {FEEDS,createFeedLoader,normalize,project} from './live/lib/renfe.js';
import {createHorarioLoader,horarioVigente} from './live/lib/horario.js';
import {LOCAL_FEEDS,RELAY,relayFirst} from './live/lib/rodalies.js';

const localData=name=>JSON.parse(readFileSync(new URL('./live/lib/data/'+name,import.meta.url),'utf8'));
const base=localData('base.json'),network=localData('network.json');
const metadata=JSON.parse(gunzipSync(readFileSync(new URL('./live/lib/data/metadata.json.gz',import.meta.url))));
const routes=Object.freeze({
  posiciones: LOCAL_FEEDS.positions,
  retrasos: LOCAL_FEEDS.updates,
  avisos: [RELAY+'/avisos','https://gtfsrt.renfe.com/alerts.json']
});
const madridDay=ms=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Madrid',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date(ms));
const common={'Cache-Control':'no-store','Content-Type':'application/json; charset=utf-8'};
const result=(status,body)=>({status,body,headers:common});

// No synthetic fallback. A daily timetable that is no longer current is not used
// to infer routes or products. Static stations remain geographical reference.
export function currentMetadata(now,source=metadata){
  const issued=Date.parse(source.generatedAt);
  return {...source,trips:Number.isFinite(issued)&&madridDay(now)===madridDay(issued)?source.trips:{}};
}
// BR-043: horario del día si es válido; si no, solo la referencia geográfica empaquetada (BR-044).
export function dailyMetadata(now,horario,source=metadata){
  if(!horarioVigente(horario,now))return {...currentMetadata(now,source),horarioFecha:null};
  const stations={...source.stations};
  for(const [id,s] of Object.entries(horario.stations||{})){
    if(stations[id])continue;
    const [x,y]=project(s.lon,s.lat);
    stations[id]={...s,x,y};
  }
  return {...source,stations,trips:horario.trips,generatedAt:horario.generatedAt,cartografiaFecha:source.generatedAt,horarioFecha:horario.fecha};
}
export function createHandler(load=createFeedLoader(),clock=Date.now,loadHorario=async()=>null){
  return async function handle(kind,method='GET'){
    if(method!=='GET')return result(405,{error:'Método no permitido'});
    if(kind==='base')return result(200,base);
    if(kind==='red')return result(200,network);
    if(Object.hasOwn(routes,kind)){
      try{
        const got=await relayFirst(load,routes[kind]);
        return {...result(200,got.data),headers:{...common,'X-Data-Source':got.via}};
      }catch{return result(502,{error:'Fuente pública no disponible'});}
    }
    if(kind!=='estado')return result(404,{error:'Ruta no encontrada'});
    const [positions,updates,horario]=await Promise.allSettled([load(FEEDS.positions),load(FEEDS.updates),loadHorario()]);
    if(positions.status!=='fulfilled')return result(502,{error:'No se pudo consultar la fuente de posiciones de Renfe'});
    const daily=dailyMetadata(clock(),horario.status==='fulfilled'?horario.value:null);
    const snapshot=normalize(positions.value,updates.status==='fulfilled'?updates.value:null,daily,clock());
    return result(200,{...snapshot,horarioFecha:daily.horarioFecha,scope:'nacional',fuentes:{renfe:{...snapshot.fuentes.renfe,via:'Renfe directo'},retrasos:{...snapshot.fuentes.retrasos,via:updates.status==='fulfilled'?'Renfe directo':null}}});
  };
}
const handler=createHandler(createFeedLoader(),Date.now,createHorarioLoader());
export const endpoint=kind=>async(req,res)=>{
  const response=await handler(kind,req.method);
  Object.entries(response.headers).forEach(([key,value])=>res.setHeader(key,value));
  res.statusCode=response.status;
  res.end(JSON.stringify(response.body));
};
