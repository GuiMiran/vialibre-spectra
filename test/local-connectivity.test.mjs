import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { readFile } from 'node:fs/promises';
import http from 'node:http';
import net from 'node:net';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

async function puertoLibre() {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.once('error', reject);
    server.listen(0, '127.0.0.1', () => {
      const { port } = server.address();
      server.close(() => resolve(port));
    });
  });
}

async function esperar(url) {
  for (let intento = 0; intento < 40; intento++) {
    try {
      const response = await fetch(url);
      if (response.ok) return response;
    } catch {}
    await new Promise((resolve) => setTimeout(resolve, 50));
  }
  throw new Error('El servidor local no arrancó: ' + url);
}

test('el Worker solo refleja orígenes CORS permitidos', async () => {
  const source = await readFile(path.join(root, 'rele', 'worker.js'), 'utf8');
  const worker = (await import('data:text/javascript;base64,' + Buffer.from(source).toString('base64'))).default;
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async () => Response.json({ header: {}, entity: [] });
  try {
    const local = await worker.fetch(new Request('https://worker.test/posiciones', {
      headers: { Origin: 'http://localhost:8080' }
    }));
    assert.equal(local.headers.get('access-control-allow-origin'), 'http://localhost:8080');

    const ajeno = await worker.fetch(new Request('https://worker.test/posiciones', {
      headers: { Origin: 'https://example.com' }
    }));
    assert.equal(ajeno.headers.get('access-control-allow-origin'), null);
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('el servidor arranca sin FIXTURES y limita el proxy a rutas conocidas', async (t) => {
  const feed = JSON.stringify({ header: { timestamp: '1' }, entity: [] });
  const upstream = http.createServer((_req, res) => {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(feed);
  });
  await new Promise((resolve) => upstream.listen(0, '127.0.0.1', resolve));
  const upstreamPort = upstream.address().port;
  const port = await puertoLibre();
  const env = { ...process.env, PORT: String(port), RELE: `http://127.0.0.1:${upstreamPort}` };
  delete env.FIXTURES;
  const child = spawn(process.execPath, ['app/dev-server.js'], { cwd: root, env, stdio: 'ignore' });
  t.after(() => {
    child.kill();
    upstream.close();
  });

  const base = `http://127.0.0.1:${port}`;
  assert.equal((await esperar(base + '/api/estado')).status, 200);
  assert.equal((await fetch(base + '/rele/posiciones')).status, 200);
  assert.equal((await fetch(base + '/rele/desconocida')).status, 404);
});
