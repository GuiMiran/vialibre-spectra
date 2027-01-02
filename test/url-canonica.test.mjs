import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';

const read = path => readFileSync(path, 'utf8');

test('las vistas históricas identifican la versión y enlazan producción sin sustituir el mapa', () => {
  for (const path of ['app/index.html', 'app/rodalies/index.html']) {
    const html = read(path);
    assert.match(html, /data-testid="version-historica"[^>]*>[\s\S]*?Versión histórica[\s\S]*?href="https:\/\/via-libre-rho\.vercel\.app\/"/);
    assert.match(html, /data-testid="mapa"/);
    assert.match(html, /id="zoom-mas"/);
  }
});

test('el build conserva Rodalies sin mostrar la etiqueta histórica', () => {
  execFileSync(process.execPath, ['scripts/build-preview.mjs'], {stdio: 'ignore'});
  const html = read('dist/rodalies/index.html');
  assert.doesNotMatch(html, /data-testid="version-historica"/);
  assert.match(html, /data-testid="mapa"/);
  assert.match(html, /id="nationTab" href="\.\.\/espana\/"/);
});
