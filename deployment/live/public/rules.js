// @spectra BR-002 BR-006 BR-007 BR-009
export const level = delay => typeof delay !== 'number' || !Number.isFinite(delay) ? 'info' : delay >= 15 ? 'grave' : delay >= 5 ? 'leve' : 'ok';

export function arrival(time, delay) {
  if (!time) return '–';
  const [hours, minutes] = time.split(':').map(Number);
  const total = ((hours * 60 + minutes + delay) % 1440 + 1440) % 1440;
  return `${String(Math.floor(total / 60)).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`;
}

export function position(train, now, reducedMotion = false) {
  if (reducedMotion || (!train.vx && !train.vy)) return [train.x, train.y];
  const seconds = Math.min(60, Math.max(0, (now - train.ts) / 1000));
  return [train.x + train.vx * seconds, train.y + train.vy * seconds];
}

export function upperMedian(delays) {
  const sorted = delays.filter(delay => typeof delay === "number" && Number.isFinite(delay)).map(delay => Math.max(0, delay)).sort((a, b) => a - b);
  return sorted.length ? sorted[Math.floor(sorted.length / 2)] : 0;
}

// Sin hora publicada no se muestra ninguna: new Date(null) sería la 01:00 de 1970.
export function horaLocal(iso) {
  const ms = typeof iso === 'string' ? Date.parse(iso) : NaN;
  return Number.isFinite(ms) ? new Date(ms).toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Madrid' }) : '';
}
// Destino que el filtro por zona no puede situar (BR-044: no se deduce la provincia por cercanía).
export const sinProvincia = estacion => !estacion?.prov || estacion.prov === 'DESCONOCIDO';

// BR-038/040 (capa 16): confirmar la base únicamente tras pintar una respuesta válida.
export function createBaseLoader(request, apply) {
  let ready = false, pending = null;
  const point = p => Array.isArray(p) && p.length === 2 && p.every(Number.isFinite);
  return function loadBase() {
    if (ready) return Promise.resolve(true);
    if (pending) return pending;
    pending = Promise.resolve().then(async () => {
      const response = await request('/api/base');
      if (!response.ok) throw new Error('Base HTTP ' + response.status);
      const base = await response.json();
      if (!base?.land || !['fra','and','mar','prt','esp'].every(k => typeof base.land[k] === 'string') ||
          !Array.isArray(base.corr) || !base.corr.every(line => Array.isArray(line) && line.every(point)) ||
          !Array.isArray(base.principales) || !base.principales.every(p => p && Number.isFinite(p.x) && Number.isFinite(p.y) && typeof p.n === 'string'))
        throw new Error('Invalid map base');
      apply(base);
      ready = true;
      return true;
    }).catch(() => false).finally(() => { pending = null; });
    return pending;
  };
}
