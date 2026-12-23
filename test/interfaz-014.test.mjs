// @spectra BR-045 BR-046 BR-047 BR-048 INV-018 · paquete 014 (constructor, sobre el build)
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, existsSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {horaLocal, sinProvincia} from '../deployment/live/public/rules.js';

execFileSync(process.execPath, ['scripts/build-preview.mjs'], {stdio: 'ignore'});
const read = p => readFileSync('dist/' + p, 'utf8');
const vistas = {espana: read('espana/index.html'), rodalies: read('rodalies/index.html')};
const hojas = html => [...html.matchAll(/<link rel="stylesheet" href="([^"]+)"/g)].map(m => m[1]);

test('AC-053 FR-060 las dos vistas comparten marca y hojas de estilo, y todas existen', () => {
  for (const [red, html] of Object.entries(vistas)) {
    assert.match(html, /<h1>Vía libre<\/h1>/);
    assert.deepEqual(hojas(html).slice(0, 2), ['../shared/style.css', '../shared/comun.css']);
    for (const h of hojas(html)) assert.ok(existsSync(h.startsWith('../') ? 'dist/' + h.slice(3) : `dist/${red}/${h}`), h);
  }
});
test('AC-053 mismo orden de bloques', () => {
  const orden = ['class="redes"', 'data-testid="cabecera"', 'data-testid="aviso-uso"', 'data-testid="mapa"', 'data-testid="total-mapa"', 'id="chips"', 'id="lista"', 'data-testid="sobre-datos"', 'data-testid="atribucion"'];
  for (const html of Object.values(vistas)) {
    const pos = orden.map(x => html.indexOf(x));
    assert.ok(pos.every(p => p > 0), String(pos)); assert.deepEqual(pos, [...pos].sort((a, b) => a - b));
  }
});
test('FR-061 el selector señala la red actual y enlaza la otra', () => {
  const actual = html => [...html.matchAll(/<a id="(\w+)" href="([^"]+)" aria-current="page"/g)].map(m => m[1]);
  assert.deepEqual(actual(vistas.espana), ['nationTab']); assert.deepEqual(actual(vistas.rodalies), ['rodTab']);
  assert.match(vistas.espana, /id="rodTab" href="\/rodalies\/"/); assert.match(vistas.rodalies, /id="nationTab" href="\.\.\/espana\/"/);
});
test('AC-054 misma leyenda y colores solo desde las variables comunes', () => {
  const leyenda = html => [...html.matchAll(/<li><span class="bola (\w+)"><\/span>([^<]+)<\/li>/g)].map(m => [m[1], m[2]]);
  assert.equal(leyenda(vistas.espana).length, 4); assert.deepEqual(leyenda(vistas.espana), leyenda(vistas.rodalies));
  assert.match(read('espana/app.js'), /ok: "var\(--verde\)", leve: "var\(--amarillo\)", grave: "var\(--naranja\)", info: "var\(--gris\)"/);
});
test('AC-055 sin aviso modal y con la línea permanente; la vista de ensayo conserva el suyo', () => {
  for (const html of Object.values(vistas)) {
    assert.doesNotMatch(html, /aria-modal|aviso-inicial/);
    assert.match(html, /data-testid="aviso-uso">App no oficial\. No es un sistema de seguridad ferroviaria\./);
  }
  assert.match(readFileSync('app/index.html', 'utf8'), /data-testid="aviso-inicial"/);
});
test('AC-056 AC-059 los detalles entran plegados; contador y límites quedan fuera del pliegue', () => {
  for (const html of Object.values(vistas)) assert.doesNotMatch(html, /<details[^>]*\sopen/);
  const r = vistas.rodalies, pliegue = r.indexOf('data-testid="vigilancia-detalle"');
  for (const id of ['contador-avisos', 'aviso-limites', 'vig-msg']) { const i = r.indexOf(id); assert.ok(i > 0 && i < pliegue, id); }
  assert.ok(r.indexOf('data-testid="exportar"') > pliegue);
});
test('AC-058 cada elemento que usa el código de España existe en su página', () => {
  const ids = new Set([...read('espana/app.js').matchAll(/\$\("([\w-]+)"\)/g)].map(m => m[1]));
  assert.ok(ids.size > 15); for (const id of ids) assert.match(vistas.espana, new RegExp(`id="${id}"`), id);
  assert.match(vistas.espana, /data-testid="zona"/);
});
test('AC-054 el GPS antiguo conserva el color de su retraso y cambia solo el contorno', () => {
  const js = read('espana/app.js');
  assert.match(js, /c\.setAttribute\("fill", COL\[nv\]\)/); assert.match(js, /"stroke-dasharray", viejo \?/);
});
test('AC-056 sin hora publicada no se muestra ninguna hora', () => {
  for (const v of [null, undefined, '', 0, 'x']) assert.equal(horaLocal(v), '');
  assert.equal(horaLocal('2026-12-23T11:22:11Z'), '12:22');
});
test('AC-058 un destino sin provincia se reconoce y no se le asigna ninguna', () => {
  for (const e of [undefined, {n: 'Nueva'}, {prov: 'DESCONOCIDO'}]) assert.equal(sinProvincia(e), true);
  assert.equal(sinProvincia({prov: 'MADRID'}), false);
});
