// The Worker entry: only the default export may live here — workerd treats every named export as an entrypoint.
import { validate, answer, weightFor, costOf } from './core.js';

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
    // validation first: a bad request costs nothing, so it need not spend the limits
    let b; try { b = validate(await req.json()); } catch { return json({ error: 'bad request' }, 400, cors); }
    // a request that may need a second paid call (language retry) is charged for both up front
    const ip = req.headers.get('CF-Connecting-IP') || 'none', delta = weightFor(b);
    const [one, all] = await Promise.all([env.PER_IP.limit({ key: ip, delta }), env.ALL.limit({ key: 'all', delta })]);
    if (!one.success || !all.success) return json({ error: 'rate' }, 429, cors);
    // the pupil's text is never logged: we promise the jury that pupils' questions are not stored
    const t0 = Date.now(), use = { prompt: 0, cached: 0, out: 0 };
    const send = async body => {
      const r = await fetch('https://openrouter.ai/api/v1/chat/completions', { method: 'POST', headers: { Authorization: 'Bearer ' + env.OPENROUTER_API_KEY, 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      if (!r.ok) throw Object.assign(new Error('upstream'), { status: r.status });
      const d = await r.json();
      const u = d.usage || {};
      use.prompt += u.prompt_tokens || 0; use.cached += u.prompt_tokens_details?.cached_tokens || 0; use.out += u.completion_tokens || 0;
      return { text: d.choices?.[0]?.message?.content || '', cost: costOf(u) };
    };
    try {
      const a = await answer(b, send);
      // one line per answer for Workers Logs: numbers only, never the pupil's words
      console.log(JSON.stringify({ mode: b.mode, era: b.era, lang: b.lang, ms: Date.now() - t0, tokens: use.prompt, cached: use.cached, out: use.out, usd: a.cost, retried: !!a.retried, blocked: !!a.blocked, verdict: a.verdict }));
      return json({ lines: a.lines, cost: a.cost, verdict: a.verdict }, 200, cors);
    }
    catch (e) { console.error(JSON.stringify({ mode: b.mode, era: b.era, lang: b.lang, ms: Date.now() - t0, error: e.status || String(e.message).slice(0, 80) })); return json({ error: 'upstream', status: e.status || 0 }, 502, cors); }
  }
};
