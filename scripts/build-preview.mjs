import {cp, mkdir, readFile, writeFile, rm} from 'node:fs/promises';
import {execFileSync} from 'node:child_process';
import {resolve} from 'node:path';

const out=resolve('dist');
await rm(out,{recursive:true,force:true});
await mkdir(out,{recursive:true});
// Paquete 012: landing en /, vista nacional (AV/LD/MD) en /espana/, Rodalies en /rodalies/
for(const f of ['index.html','fondo-tren.jpg','captura-rodalies.jpg']) {
  await cp('landing/'+f,out+'/'+f);
}
await mkdir(out+'/espana',{recursive:true});
for(const f of ['index.html','app.js','style.css','rules.js']) {
  await cp('deployment/live/public/'+f,out+'/espana/'+f);
}
{
  const pn=out+'/espana/index.html';
  let hn=await readFile(pn,'utf8');
  hn=hn.replace('<a id="nationTab" href="/">','<a id="nationTab" href="/espana/">');
  await writeFile(pn,hn);
}
await mkdir(out+'/rodalies',{recursive:true});
for(const f of ['index.html','adaptador.js','pagina.js','rodalies.css']) {
  await cp('app/rodalies/'+f,out+'/rodalies/'+f);
}
await mkdir(out+'/rodalies/data',{recursive:true});
for(const f of ['base-cat.json','rodalies-gtfs.json','LICENCIA.md']) {
  await cp('app/rodalies/data/'+f,out+'/rodalies/data/'+f);
}
await mkdir(out+'/shared',{recursive:true});
for(const f of ['app.js','style.css','vigilante.js']) {
  await cp('app/'+f,out+'/shared/'+f);
}
const p=out+'/rodalies/index.html';
let html=await readFile(p,'utf8');
for(const f of ['app.js','style.css','vigilante.js']) {
  html=html.replaceAll('../'+f,'../shared/'+f);
}
html=html.replace('<script src="adaptador.js"></script>','<script src="config-vercel.js"></script>\n  <script src="adaptador.js"></script>');
html=html.replace('<div class="estado-datos">','<nav aria-label="Red ferroviaria"><a href="../espana/" style="color:inherit">España · AV/LD/MD</a> · <strong>Rodalies</strong></nav>\n    <div class="estado-datos">');
await writeFile(p,html);
await writeFile(out+'/rodalies/config-vercel.js',"window.VIALIBRE_CONFIG = Object.assign(window.VIALIBRE_CONFIG || {}, {rele: location.origin + '/api'});\n");
let sha=process.env.VERCEL_GIT_COMMIT_SHA;
if(!sha){try{sha=execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8',stdio:['ignore','pipe','ignore']}).trim();}catch{}}
if(!/^[a-f0-9]{40}$/i.test(sha||''))sha=null;
if(process.env.VERCEL==='1'&&!sha)throw new Error('No Git commit SHA: refusing unverifiable Vercel release');
await writeFile(out+'/version.json',JSON.stringify({proyecto:'vialibre',sha,change:'011',modo:'datos-reales'},null,2)+'\n');
console.log('Build 012: landing + national (/espana/) + Rodalies; commit',sha||'not available (local)');
