import fs from 'fs';
import * as topo from 'topojson-client';
import { geoMercator, geoPath } from 'd3-geo';
const world = JSON.parse(fs.readFileSync('node_modules/world-atlas/countries-10m.json'));
const fc = topo.feature(world, world.objects.countries);
const by = n => fc.features.find(f => f.properties.name === n);
const names = { esp: 'Spain', prt: 'Portugal', fra: 'France', and: 'Andorra', mar: 'Morocco' };
// Quitar Canarias del polígono de España
const esp = JSON.parse(JSON.stringify(by('Spain')));
esp.geometry.coordinates = esp.geometry.coordinates.filter(p => p[0][0][1] > 34);
const feats = { esp, prt: JSON.parse(JSON.stringify(by('Portugal'))), fra: by('France'), and: by('Andorra'), mar: by('Morocco') };
feats.prt.geometry.coordinates = feats.prt.geometry.coordinates.filter(p => p[0][0][1] > 36); // sin Azores/Madeira
const proj = geoMercator().fitExtent([[0, 0], [960, 820]], esp);
// Recortar Francia y Marruecos a la vista
const clip = geoMercator().fitExtent([[0, 0], [960, 820]], esp).clipExtent([[-260, -200], [1220, 1060]]);
const path = geoPath(clip);
const r = s => s.replace(/(\d+\.\d)\d+/g, '$1');
const land = {}; for (const k in feats) land[k] = r(path(feats[k]) || '');
const P = (lat, lon) => { const [x, y] = proj([lon, lat]); return [Math.round(x * 10) / 10, Math.round(y * 10) / 10]; };
// Estaciones: coordenadas aproximadas de estaciones reales
const S = {
 MAD:['Madrid-Pta. Atocha','Madrid',40.4066,-3.6892], CHA:['Madrid-Chamartín','Madrid',40.4722,-3.6825],
 BCN:['Barcelona-Sants','Barcelona',41.379,2.140], ZAZ:['Zaragoza-Delicias','Zaragoza',41.658,-0.9116],
 VLC:['València Joaquín Sorolla','Valencia',39.4594,-0.3822], SVQ:['Sevilla-Santa Justa','Sevilla',37.3917,-5.975],
 COR:['Córdoba','Córdoba',37.8885,-4.7895], AGP:['Málaga-María Zambrano','Málaga',36.7118,-4.432],
 GRX:['Granada','Granada',37.184,-3.609], ALC:['Alicante-Terminal','Alicante',38.3445,-0.4955],
 MUR:['Murcia del Carmen','Murcia',37.9755,-1.1293], VLL:['Valladolid-Campo Grande','Valladolid',41.644,-4.729],
 LEO:['León','León',42.596,-5.579], OVI:['Oviedo','Asturias',43.366,-5.856], GIJ:['Gijón','Asturias',43.54,-5.67],
 SDR:['Santander','Cantabria',43.46,-3.81], BIO:['Bilbao-Abando','Bizkaia',43.261,-2.927], VIT:['Vitoria-Gasteiz','Araba/Álava',42.841,-2.672],
 SSE:['Donostia-San Sebastián','Gipuzkoa',43.317,-1.979], PNA:['Pamplona','Navarra',42.825,-1.66], LOG:['Logroño','La Rioja',42.459,-2.444],
 BUR:['Burgos Rosa Manzano','Burgos',42.372,-3.667], SEG:['Segovia-Guiomar','Segovia',40.91,-4.092], ZAM:['Zamora','Zamora',41.51,-5.74],
 OUR:['Ourense','Ourense',42.351,-7.863], SCQ:['Santiago de Compostela','A Coruña',42.871,-8.544], LCG:['A Coruña','A Coruña',43.354,-8.409],
 VGO:['Vigo-Urzáiz','Pontevedra',42.235,-8.712], GRO:['Girona','Girona',41.979,2.817], FIG:['Figueres Vilafant','Girona',42.265,2.942],
 TGC:['Camp de Tarragona','Tarragona',41.191,1.272], LEI:['Lleida Pirineus','Lleida',41.62,0.633], CUE:['Cuenca Fernando Zóbel','Cuenca',40.039,-2.153],
 ALB:['Albacete Los Llanos','Albacete',38.999,-1.851], CRE:['Ciudad Real','Ciudad Real',38.987,-3.918], PTL:['Puertollano','Ciudad Real',38.691,-4.109],
 TOL:['Toledo','Toledo',39.862,-4.016], CAD:['Cádiz','Cádiz',36.529,-6.293], HUV:['Huelva','Huelva',37.258,-6.95],
 BJZ:['Badajoz','Badajoz',38.886,-6.98], CAC:['Cáceres','Cáceres',39.462,-6.385], SAL:['Salamanca','Salamanca',40.972,-5.672],
 LEI2:null, ALM:['Almería','Almería',36.837,-2.456], CAS:['Castelló de la Plana','Castellón',39.988,-0.052],
 ANT:['Antequera AV','Málaga',37.027,-4.562], JAE:['Jaén','Jaén',37.779,-3.795], PAL:['Palencia','Palencia',42.012,-4.534],
 AVI:['Ávila','Ávila',40.656,-4.682], GUA:['Guadalajara-Yebes','Guadalajara',40.592,-3.188], CAL:['Calatayud','Zaragoza',41.353,-1.643],
 HUE:['Huesca','Huesca',42.133,-0.411], TER:['Teruel','Teruel',40.343,-1.108], MER:['Mérida','Badajoz',38.918,-6.338], PON:['Pontevedra','Pontevedra',42.421,-8.637],
};
delete S.LEI2;
let i = 0; const est = {}; const cod = {};
for (const k in S) { const [n, prov, la, lo] = S[k]; const [x, y] = P(la, lo); const c = String(10000 + (i++) * 137).padStart(5, '0'); cod[k] = c; est[c] = { n, prov, x, y, lat: la, lon: lo, k }; }
const principales = ['MAD','BCN','VLC','SVQ','BIO','ZAZ','AGP','LCG','VLL','ALC','OVI','GRX'].map(k => ({ n: { MAD:'Madrid',BCN:'Barcelona',VLC:'València',SVQ:'Sevilla',BIO:'Bilbao',ZAZ:'Zaragoza',AGP:'Málaga',LCG:'A Coruña',VLL:'Valladolid',ALC:'Alicante',OVI:'Oviedo',GRX:'Granada'}[k], x: est[cod[k]].x, y: est[cod[k]].y }));
fs.writeFileSync('geo.json', JSON.stringify({ land, est, cod, principales }));
console.log(Object.keys(est).length, 'estaciones', Object.values(land).map(s => s.length));
