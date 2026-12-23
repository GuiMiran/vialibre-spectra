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
  if(!horario||!/^\d{8}$/.test(horario.fecha||'')||!horario.trips||typeof horario.trips!=='object')return false;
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
        saved=data;
        next=clock()+(horarioVigente(data,clock())?HORA:60000);
      }catch{next=clock()+60000;}
      return saved;
    })().finally(()=>{pending=null;});
    return pending;
  };
}
