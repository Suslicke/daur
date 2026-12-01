// The Worker entry: only the default export may live here — workerd treats every named export as an entrypoint.
import { validate, request, finalize } from './core.js';

const ORIGINS = ['https://suslicke.github.io', 'http://localhost:8000', 'http://127.0.0.1:8000'];
const json = (o, status, h) => new Response(JSON.stringify(o), { status, headers: { ...h, 'Content-Type': 'application/json' } });

export default {
  async fetch(req, env) {
    const origin = req.headers.get('Origin') || '';
    const cors = { 'Access-Control-Allow-Origin': ORIGINS.includes(origin) ? origin : ORIGINS[0], 'Access-Control-Allow-Methods': 'POST', 'Access-Control-Allow-Headers': 'Content-Type', Vary: 'Origin' };
    if (req.method === 'OPTIONS') return new Response(null, { headers: cors });
    if (req.method !== 'POST' || !ORIGINS.includes(origin)) return json({ error: 'forbidden' }, 403, cors);
    // Origin only keeps other websites out; scripts can fake it. What bounds the bill: these Cloudflare rate limits
    // (per location, see wrangler.toml) and the spend limit on the OpenRouter key.
    // A whole school class usually shares one IP, so the per-IP limit is sized for a class, not for one pupil.
    const ip = req.headers.get('CF-Connecting-IP') || 'none';
    const [one, all] = await Promise.all([env.PER_IP.limit({ key: ip }), env.ALL.limit({ key: 'all' })]);
    if (!one.success || !all.success) return json({ error: 'rate' }, 429, cors);
    let b; try { b = validate(await req.json()); } catch { return json({ error: 'bad request' }, 400, cors); }
    // the pupil's text is never logged: we promise the jury that pupils' questions are not stored
    const r = await fetch('https://openrouter.ai/api/v1/chat/completions', { method: 'POST', headers: { Authorization: 'Bearer ' + env.OPENROUTER_API_KEY, 'Content-Type': 'application/json' }, body: JSON.stringify(request(b)) });
    if (!r.ok) return json({ error: 'upstream', status: r.status }, 502, cors);
    const d = await r.json(), f = finalize(d.choices?.[0]?.message?.content || '', b);
    return json({ lines: f.lines, cost: d.usage?.cost ?? null }, 200, cors);
  }
};
