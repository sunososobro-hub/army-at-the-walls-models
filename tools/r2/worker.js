/* meshmoor-upload: the only door into the R2 bucket (docs/r2-plan.md). Players never touch this Worker, they read the bucket's own domain.
 * There is no password to keep: GitHub signs a short-lived token (OIDC) for the workflow run, and only a push to main of this repository is let in.
 * Files (o/) and lists (r/) are only ever added: nothing here deletes or overwrites them, so a released version cannot change or disappear.
 * Only the small pointers in v/ (which version is live, a game's settings) are replaced, and browsers keep those for a minute at most. */
const REPO = 'sunososobro-hub/meshmoor', OWNER_ID = '243713070', AUD = 'meshmoor-upload', ISS = 'https://token.actions.githubusercontent.com';
const KEY = /^(o\/[0-9a-f]{40}(\.[a-z0-9]{1,8})?|r\/[0-9a-f]{40}\.json)$/, LIVE = /^v\/([a-z0-9-]+\/(version|config)|main)\.json$/, MAX_BYTES = 90e6, SKEW_S = 60;
const TYPES = { glb: 'model/gltf-binary', gltf: 'model/gltf+json', json: 'application/json', jpg: 'image/jpeg', jpeg: 'image/jpeg', png: 'image/png', webp: 'image/webp', md: 'text/plain; charset=utf-8', txt: 'text/plain; charset=utf-8' };
const say = (o, status = 200) => Response.json(o, { status });
const bytes = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
const part = s => JSON.parse(new TextDecoder().decode(bytes(s)));

async function allowed(req, env) {
  const t = (req.headers.get('authorization') || '').replace(/^Bearer /, '').split('.'); if (t.length !== 3) return false;
  const h = part(t[0]), c = part(t[1]), now = Date.now() / 1000; if (h.alg !== 'RS256') return false;
  const keys = (await (await fetch(env.JWKS_URL || ISS + '/.well-known/jwks', { cf: { cacheTtl: 3600 } })).json()).keys, jwk = keys.find(k => k.kid === h.kid); if (!jwk) return false;
  const key = await crypto.subtle.importKey('jwk', { kty: jwk.kty, n: jwk.n, e: jwk.e }, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['verify']);
  if (!await crypto.subtle.verify('RSASSA-PKCS1-v1_5', key, bytes(t[2]), new TextEncoder().encode(t[0] + '.' + t[1]))) return false;
  return c.iss === ISS && c.aud === AUD && c.exp > now - SKEW_S && c.nbf < now + SKEW_S && c.repository === REPO && c.repository_owner_id === OWNER_ID
    && c.ref === 'refs/heads/main' && ['push', 'workflow_dispatch'].includes(c.event_name);
}

export default {
  async fetch(req, env) {
    try { if (!await allowed(req, env)) return say({ error: 'not allowed' }, 403) } catch (e) { return say({ error: 'not allowed' }, 403) }
    const key = new URL(req.url).pathname.slice(1);
    if (req.method === 'GET' && key === 'have') {
      const have = []; let cursor; do { const l = await env.BUCKET.list({ cursor }); have.push(...l.objects.map(o => o.key)); cursor = l.truncated ? l.cursor : null } while (cursor);
      return say({ have });
    }
    const live = LIVE.test(key); if (req.method !== 'PUT' || !live && !KEY.test(key)) return say({ error: 'bad request' }, 400);
    const sha256 = req.headers.get('x-sha256') || '', size = Number(req.headers.get('content-length'));
    if (!/^[0-9a-f]{64}$/.test(sha256) || !size || size > MAX_BYTES) return say({ error: 'needs x-sha256 and a sane content-length' }, 400);
    const put = await env.BUCKET.put(key, req.body, { sha256, ...(live ? {} : { onlyIf: new Headers({ 'if-none-match': '*' }) }),
      httpMetadata: { contentType: TYPES[key.split('.')[1]] || 'application/octet-stream', cacheControl: live ? 'public, max-age=60' : 'public, max-age=31536000, immutable' } });
    return say({ key, stored: !!put });      /* false = it was already there, left alone */
  },
};
