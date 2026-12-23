import {gunzipSync} from 'node:zlib';
// BR-043: URL fija; ninguna parte procede de la petición del cliente.
export const HORARIO_URL='https://raw.githubusercontent.com/GuiMiran/vialibre-spectra/datos-horario/horario-nacional.json.gz';
const HORA=3600000;
const madrid=ms=>{
  const p=Object.fromEntries(new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Madrid',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',hourCycle:'h23'}).formatToParts(new Date(ms)).map(x=>[x.type,x.value]));
  return {fecha:p.year+p.month+p.day,hora:Number(p.hour)};
};
const vispera=fecha=>new Date(Date.UTC(+fecha.slice(0,4),+fecha.slice(4,6)-1,+fecha.slice(6,8)-1)).toISOString().slice(0,10).replaceAll('-','');

export function horarioVigente(horario,now){
  if(!horario||!/^\d{8}$/.test(horario.fecha||'')||!horario.trips||typeof horario.trips!=='object'||Array.isArray(horario.trips))return false;
  if(Object.values(horario.trips).some(t=>!t||typeof t!=='object'||Array.isArray(t)||!Array.isArray(t.stops)||t.stops.some(s=>!Array.isArray(s)||typeof s[0]!=='string'||typeof s[1]!=='string')))return false;
  if(horario.stations!==undefined&&(!horario.stations||typeof horario.stations!=='object'||Array.isArray(horario.stations)||Object.values(horario.stations).some(s=>!s||typeof s!=='object'||Array.isArray(s)||typeof s.n!=='string'||!Number.isFinite(s.lat)||!Number.isFinite(s.lon))))return false;
  const hoy=madrid(now);
  return horario.fecha===hoy.fecha||(hoy.hora<6&&horario.fecha===vispera(hoy.fecha));
}

// Devuelve el último horario leído o null. Un fallo no bloquea las posiciones y se reintenta al minuto.
export function createHorarioLoader(fetchImpl=fetch,clock=Date.now){
  let saved=null,next=0,pending=null;
  return function load(){
    if(clock()<next)return Promise.resolve(saved);
    pending??=(async()=>{
      try{
        const response=await fetchImpl(HORARIO_URL,{signal:AbortSignal.timeout(4000)});
        if(!response.ok)throw new Error('Horario HTTP '+response.status);
        const data=JSON.parse(gunzipSync(Buffer.from(await response.arrayBuffer())));
        // Una descarga malformada o de otro día no sustituye a un horario ya leído.
        if(!saved||horarioVigente(data,clock()))saved=data;
        next=clock()+(horarioVigente(data,clock())?HORA:60000);
      }catch{next=clock()+60000;}
      return saved;
    })().finally(()=>{pending=null;});
    return pending;
  };
}
