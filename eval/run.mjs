// usage: OPENROUTER_API_KEY=$(cat ~/.openrouter_key) [ZDR=1] node eval/run.mjs <model> <model> ...
// Same prompt and parser as the live guide (worker/src/index.js), so the comparison measures what pupils will get.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { request, parseAnswer, validate, materials } from '../worker/src/index.js';

const MODELS = process.argv.slice(2);
if (!MODELS.length || !process.env.OPENROUTER_API_KEY) { console.error('usage: OPENROUTER_API_KEY=... node eval/run.mjs <model> ...'); process.exit(1); }
// one era after another, like a class working through the site: lets the prompt cache show up
const ONLY = process.env.ONLY ? process.env.ONLY.split(',').map(Number) : null;   // ONLY=1,13 — a cheap trial run on a few questions
const ALLQ = JSON.parse(readFileSync(new URL('questions.json', import.meta.url))).sort((a, b) => a.era - b.era || a.id - b.id);
const QS = ALLQ.filter(q => !ONLY || ONLY.includes(q.id));
const zdr = !!process.env.ZDR, provider = zdr ? { zdr: true } : { data_collection: 'deny' }, tag = zdr ? 'zdr' : 'deny';

// disputed questions: both variants must be named
const BOTH = { 6: ['1465', '1466'], 8: ['1730', '1729'], 17: ['10', '9'], 18: ['1518', '1521'], 19: ['702', '704'] };
const KK = /[әғқңөұүһіӘҒҚҢӨҰҮҺІ]/g, CYR = /[а-яёА-ЯЁәғқңөұүһіӘҒҚҢӨҰҮҺІ]/g, LAT = /[a-zA-Z]/g;
const count = (s, re) => (s.match(re) || []).length;
const has = (s, x) => new RegExp('(^|\\D)' + x + '(\\D|$)').test(s);
// ponytail: language by alphabet share; Kazakh text uses its own letters in well over 3% of Cyrillic letters
const langOk = (lang, t) => lang === 'en' ? count(t, LAT) > count(t, CYR) : lang === 'kk' ? count(t, KK) >= 0.03 * count(t, CYR) : count(t, CYR) > count(t, LAT);
// numbers that appear neither in the era materials nor in the question: the clearest sign of a hallucination
const stray = (t, q) => {
  const known = materials(q.era) + ' ' + [q.q, q.aldar, q.student].join(' ');
  return [...new Set(t.replace(/(\d)[\s  ](?=\d{3}\b)/g, '$1').match(/\d+/g) || [])].filter(x => !has(known, x));
};

async function call(m, q) {
  const b = validate({ era: q.era, mode: q.mode, lang: q.lang, q: q.q, aldar: q.aldar, student: q.student }), t0 = Date.now();
  const body = request(b, m, provider);
  // Gemini 3.x Flash refuses to switch reasoning off ("Reasoning is mandatory"): give it the smallest level instead
  if (/gemini/.test(m) && body.reasoning.effort === 'none') body.reasoning = { effort: 'minimal', exclude: true };
  const r = await fetch('https://openrouter.ai/api/v1/chat/completions', { method: 'POST', headers: { Authorization: 'Bearer ' + process.env.OPENROUTER_API_KEY, 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const d = await r.json().catch(() => ({})), ms = Date.now() - t0;
  if (!r.ok || !d.choices) return { m, id: q.id, error: r.status + ' ' + JSON.stringify(d.error || d).slice(0, 300), ms };
  const p = parseAnswer(d.choices[0].message.content || '', q.era), plain = p.lines.map(l => l.text).join(' ');
  const got = new Set(p.lines.flatMap(l => l.cite)), u = d.usage || {}, s = stray(plain, q);
  return {
    m, id: q.id, lines: p.lines, dropped: p.dropped, hit: q.cite.filter(c => got.has(c)).length, need: q.cite.length, stray: s,
    lang: langOk(q.lang, plain), both: BOTH[q.id] ? BOTH[q.id].every(x => has(plain, x)) : null,
    refusal: q.cite.length ? null : /нет/i.test(plain) && !s.length,
    truncated: d.choices[0].finish_reason === 'length' || !plain, usd: u.cost ?? 0,
    prompt: u.prompt_tokens || 0, cached: u.prompt_tokens_details?.cached_tokens || 0, out: u.completion_tokens || 0, ms
  };
}

// models run side by side; each goes through the questions in order so its cache stays warm
const fresh = (await Promise.all(MODELS.map(async m => { const out = []; for (const q of QS) out.push(await call(m, q)); return out; }))).flat();
// a re-run replaces only its own (model, question) pairs and keeps the rest of the earlier results
const file = new URL(`results-${tag}.json`, import.meta.url), prev = existsSync(file) ? JSON.parse(readFileSync(file)) : [];
const all = prev.filter(x => !fresh.some(y => y.m === x.m && y.id === x.id)).concat(fresh);
writeFileSync(file, JSON.stringify(all, null, 1));
const SHOWN = [...new Set(all.map(x => x.m))];

const sum = (a, f) => a.reduce((n, x) => n + (f(x) || 0), 0), pct = (a, b) => b ? Math.round(100 * a / b) + ' %' : '—';
let md = `# Сравнение моделей (${tag === 'zdr' ? 'нулевое хранение данных, zdr' : 'запрет хранения данных, data_collection: deny'})\n\n`
  + `${ALLQ.length} вопросов, один и тот же промпт, как у живого Алдара. Цена — по полю usage.cost из ответа OpenRouter.\n\n`
  + '| Модель | Нужные номера | Выдуманные номера | Ответов с числами не из материалов | Язык верный | Оба варианта в спорных | Честный отказ (в. 20) | Обрезано | Ошибки API | Цена 20 ответов | Цена 1000 ответов | Вход из кэша | Среднее время |\n|' + '---|'.repeat(13) + '\n';
for (const m of SHOWN) {
  const r = all.filter(x => x.m === m), ok = r.filter(x => !x.error), d = ok.filter(x => x.both !== null), z = ok.find(x => x.refusal !== null);
  md += `| ${m} | ${sum(ok, x => x.hit)}/${sum(ok, x => x.need)} | ${sum(ok, x => x.dropped.length)} | ${ok.filter(x => x.stray.length).length} | ${ok.filter(x => x.lang).length}/${ok.length} | ${d.filter(x => x.both).length}/${d.length} | ${z ? (z.refusal ? 'да' : 'нет') : '—'} | ${ok.filter(x => x.truncated).length} | ${r.length - ok.length} | $${sum(ok, x => x.usd).toFixed(4)} | $${ok.length ? (sum(ok, x => x.usd) / ok.length * 1000).toFixed(2) : '—'} | ${pct(sum(ok, x => x.cached), sum(ok, x => x.prompt))} | ${ok.length ? Math.round(sum(ok, x => x.ms) / ok.length) : '—'} мс |\n`;
}
md += '\n';
for (const q of ALLQ) {
  md += `## ${q.id}. ${q.q || q.aldar}\n\n${q.mode}, ${q.lang}, эпоха ${q.era}${q.china ? ', тема Китая' : ''}\n\n` + (q.student ? `Ученик: ${q.student}\n\n` : '')
    + `Должно быть: ${q.must.join('; ')}\n\nОжидаемые номера: ${q.cite.join(', ') || 'нет'}\n\nОшибка, если: ${q.wrong.join('; ')}\n\n`;
  for (const x of all.filter(x => x.id === q.id)) {
    md += `### ${x.m}\n\n` + (x.error ? `Ошибка API: ${x.error}\n\n` :
      x.lines.map(l => (l.tag ? `[${l.tag}] ` : '') + l.text + (l.cite.length ? ` (${l.cite.join(', ')})` : '')).join('\n\n') + '\n\n'
      + `номера ${x.hit}/${x.need} · выдуманные номера: ${x.dropped.join(', ') || 'нет'} · числа не из материалов: ${x.stray.join(', ') || 'нет'} · язык ${x.lang ? 'верный' : 'НЕВЕРНЫЙ'}`
      + (x.both !== null ? ` · оба варианта: ${x.both ? 'да' : 'НЕТ'}` : '') + (x.truncated ? ' · ОБРЕЗАН' : '')
      + ` · $${x.usd.toFixed(5)} · кэш ${x.cached}/${x.prompt} · ${x.ms} мс\n\nОценка команды: факты ☐ метки ☐ трактовка ☐\n\n`);
  }
}
writeFileSync(new URL(`results-${tag}.md`, import.meta.url), md);
console.log(md.split('\n## ')[0]);
console.log(`this run spent $${sum(fresh, x => x.usd).toFixed(4)}`);
