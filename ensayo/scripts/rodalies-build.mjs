// Genera app/rodalies/data/base-cat.json desde rodalies-gtfs.json (Renfe, CC BY 4.0),
// límites provinciales del IGN (es-atlas, CC BY 4.0) y Natural Earth (dominio público).
// Uso: node rodalies-build.mjs <rodalies-gtfs.json> <salida base-cat.json>
// Requiere: npm i world-atlas@2 es-atlas@0.6 topojson-client@3 d3-geo@3
import fs from 'fs';
import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const topo = require('topojson-client');
const { geoMercator, geoPath, geoContains } = require('d3-geo');
const [, , entrada, salida] = process.argv;
const g = JSON.parse(fs.readFileSync(entrada, 'utf8'));
const prov = require('es-atlas/es/provinces.json');
const provs = topo.feature(prov, prov.objects.provinces).features;
const cat = provs.filter(f => ['Barcelona', 'Girona', 'Lleida', 'Tarragona'].includes(f.properties.name));
const world = require('world-atlas/countries-10m.json');
const paises = topo.feature(world, world.objects.countries).features;
const pais = n => paises.find(f => f.properties.name === n);
const fc = { type: 'FeatureCollection', features: cat };
const proj = geoMercator().fitExtent([[0, 0], [960, 820]], fc);
const clip = geoMercator().scale(proj.scale()).translate(proj.translate()).clipExtent([[-250, -200], [1200, 1050]]);
const path = geoPath(clip);
const r = s => (s || '').replace(/(\d+\.\d)\d+/g, '$1');
const land = { esp: r(path(pais('Spain'))), fra: r(path(pais('France'))), and: r(path(pais('Andorra'))) };
cat.forEach(f => { land['prov-' + f.properties.name.toLowerCase()] = r(path(f)); });
const P = (la, lo) => proj([lo, la]).map(v => Math.round(v * 10) / 10);
const estaciones = {};
for (const [id, n, la, lo] of g.estaciones) {
  const pf = provs.find(f => geoContains(f, [lo, la]));
  const [x, y] = P(la, lo);
  estaciones[id] = { n, prov: pf ? pf.properties.name : null, x, y };
}
const lineas = {};
for (const [k, v] of Object.entries(g.lineas)) lineas[k] = { color: '#' + v.color, puntos: v.trazados[0].map(([la, lo]) => P(la, lo)) };
const R = 6371, lat0 = 41.5 * Math.PI / 180;
const out = {
  fuente: 'Renfe Data (CC BY 4.0) · Límites: © Instituto Geográfico Nacional (CC BY 4.0) · Natural Earth',
  proyeccion: { tipo: 'mercator', escala: proj.scale(), traslacion: proj.translate() },
  escalaKm: proj.scale() / (R * Math.cos(lat0)),
  land, lineas, estaciones,
  principales: [['Barcelona', 41.385, 2.173], ['Girona', 41.979, 2.821], ['Tarragona', 41.119, 1.245], ['Lleida', 41.617, 0.62], ['Manresa', 41.728, 1.824], ['Vic', 41.93, 2.254], ['Reus', 41.155, 1.107], ['Mataró', 41.54, 2.445]].map(([n, la, lo]) => { const [x, y] = P(la, lo); return { n, x, y }; })
};
fs.writeFileSync(salida, JSON.stringify(out));
const sinProv = Object.values(estaciones).filter(e => !e.prov).length;
console.log('estaciones', Object.keys(estaciones).length, 'sin provincia', sinProv, 'lineas', Object.keys(lineas).length, 'escalaKm', out.escalaKm.toFixed(3), 'bytes', JSON.stringify(out).length);
