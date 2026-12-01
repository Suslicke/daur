# Алдар Косе через сервер: план реализации

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Цель:** Алдар отвечает настоящим ИИ у любого посетителя без ключа, в трёх режимах (A — вопрос, B — находка, C — спор версий), со ссылками только на реальные материалы и с ценой каждого ответа.

**Архитектура:** Браузер → Cloudflare Worker (проверка запроса, сборка промпта, сверка номеров материалов) → OpenRouter (`data_collection: "deny"`) → модель. Материалы эпох выгружаются из `index.html` в `worker/corpus.json`. Модель выбираем по сравнению четырёх моделей на 20 контрольных вопросах (`eval/questions.json`).

**Технологии:** Cloudflare Workers (`wrangler`), OpenRouter Chat Completions, Node 22 (`node:assert`, импорт JSON), без новых зависимостей на сайте.

**Сроки:** финал 4 декабря, рабочих дней два — 2 и 3 декабря.

| День | Что делаем |
|---|---|
| 2 декабря, до 12:00 | **Подтвердить участие ответом на письмо оргкомитета** (п. 8.5) |
| 2 декабря | Задачи 1–5: выгрузка материалов, Worker, проверки, сравнение моделей, выбор модели, деплой |
| 3 декабря | Задачи 6–9: сайт через Worker, режимы B и C, цена ответа. Вечером — запасное видео и слайды |
| 4 декабря | Финал |

**Если не успеваем, режем в таком порядке:** сначала режим C, потом строку с ценой. Режимы A и B оставляем обязательно.

**Схема номеров материалов:** `d<i>` — дата, индекс в `DATES`; `p<i>` — человек, индекс в `PEOPLE`; `f<эпоха>.<i>` — находка сцены; `e<i>` — событие из `EVENTS`; `a<эпоха>` — описание эпохи.

**Внимание:** в `index.html` сейчас идут чужие правки. Ориентируйтесь на имена функций, а не на номера строк.

---

### Задача 1: Выгрузка материалов для Worker

**Файлы:**
- Изменить: `index.html` — сразу после определения `ldocs`
- Создать: `worker/corpus.json`

**Шаг 1: Добавить функцию выгрузки в `index.html`** (после `const ldocs = ...`)

```js
// ponytail: dev-only export of the guide's materials for the Worker; after content changes run copy(daurCorpus()) in DevTools and paste into worker/corpus.json
window.daurCorpus = () => {
  const L = l => Array.isArray(l) ? l : [null, l];
  return JSON.stringify({
    about: Object.keys(ROOMS).map(k => ({ id: 'a' + k, era: +k, label: ERAS[k][0], lines: [[null, PN[k][1]], [null, ROOMS[k].about]] })),
    finds: Object.keys(ROOMS).flatMap(k => ROOMS[k].finds.map((f, i) => ({ id: 'f' + k + '.' + i, era: +k, label: f.t, lines: f.s }))),
    dates: DATES.map((d, i) => ({ id: 'd' + i, era: eraOf(d), label: d[0] + ' · ' + d[2], lines: [['f', d[3]]], note: d[5] || '', url: d[4] })),
    people: PEOPLE.map((x, i) => ({ id: 'p' + i, era: x[0], label: x[1] + ' — ' + x[2], lines: plines(x).map(L), note: x[5] || '', url: x[4] })),
    events: EVENTS.map((e, i) => ({ id: 'e' + i, era: e.era, label: e.t, lines: [e.lead, e.cause, e.after].filter(Boolean).map(L) }))
  }, null, 1);
};
```

**Шаг 2: Выгрузить файл**

Запустить `python3 -m http.server 8000`, открыть `http://localhost:8000`, в DevTools выполнить `copy(daurCorpus())` и вставить результат в `worker/corpus.json`.

Проверка: `node -e "const c=require('./worker/corpus.json');for(const k in c)console.log(k,c[k].length)"`
Ожидается: `about 8`, `finds 64` (или сколько находок на сайте), `dates 46`, `people` и `events` — больше нуля. Если у какой-то записи `era` равно `null` или `NaN`, исправить выгрузку.

**Шаг 3: Commit**

```bash
git add index.html worker/corpus.json
git commit -m "feat: export guide materials for the Worker"
```

---

### Задача 2: Ядро Worker — промпт, разбор ответа, проверка запроса

**Файлы:**
- Создать: `worker/src/index.js`
- Создать: `worker/test.mjs`

**Шаг 1: Написать проверки** (`worker/test.mjs`)

```js
import assert from 'node:assert/strict';
import { parseAnswer, buildPrompt, validate } from './src/index.js';
import corpus from './corpus.json' with { type: 'json' };
import qs from '../eval/questions.json' with { type: 'json' };

// 1. invented material ids are dropped, real ones kept
const p = parseAnswer('[Факт] Аббасиды разбили Тан. [[d2]] [[d999]]\nВ материалах этой эпохи этого нет.', 3);
assert.deepEqual(p.lines[0], { tag: 'Факт', text: 'Аббасиды разбили Тан.', cite: ['d2'] });
assert.deepEqual(p.dropped, ['d999']);
assert.equal(p.lines[1].tag, null);

// 2. stable parts first (prompt cache), the question last
const m = buildPrompt(validate({ era: 3, mode: 'ask', lang: 'ru', q: 'Кто победил?' }));
assert.equal(m[0].role, 'system');
assert.ok(m[0].content[1].text.includes('[[d2]]'));
assert.ok(m.at(-1).content.includes('Кто победил?'));

// 3. bad input is rejected
assert.throws(() => validate({ era: 9, mode: 'ask', lang: 'ru' }));
assert.throws(() => validate({ era: 3, mode: 'hack', lang: 'ru' }));

// 4. every expected id of the eval exists in its era
const ids = new Set(Object.values(corpus).flat().map(x => x.era + ':' + x.id));
for (const q of qs) for (const c of q.cite) assert.ok(ids.has(q.era + ':' + c), `вопрос ${q.id}: нет ${c} в эпохе ${q.era}`);

console.log('ok');
```

**Шаг 2: Убедиться, что проверки падают**

Run: `node worker/test.mjs`
Expected: FAIL — `Cannot find module './src/index.js'`

**Шаг 3: Написать ядро** (`worker/src/index.js`)

```js
import corpus from '../corpus.json' with { type: 'json' };

export const MODEL = 'anthropic/claude-haiku-5.5'; // ponytail: set to the eval winner; one line to switch models
const TAGN = { f: 'Факт', r: 'Реконструкция', v: 'Версия' };
const MODES = ['ask', 'find', 'dispute'];
const LANGS = { ru: 'по-русски', kk: 'по-казахски', en: 'по-английски' };
const ALL = Object.values(corpus).flat();

const RULES = `Ты — Алдар Косе, находчивый герой казахских сказок и проводник школьников по истории Казахстана. Говори живо, можно с одной лёгкой шуткой, но шутка не должна менять смысл фактов.
Правила:
1. Опирайся только на материалы эпохи ниже. Не добавляй дат, имён и цифр, которых в них нет.
2. Если ответа в материалах нет, напиши: «В материалах этой эпохи этого нет» — и подскажи, о чём здесь можно спросить.
3. Не больше пяти коротких строк.
4. Каждую строку с фактом начинай с метки [Факт], [Реконструкция] или [Версия] — такой же, как у использованного материала. Метки всегда пиши по-русски.
5. В конце такой строки укажи номера использованных материалов в двойных скобках, например [[d12]] или [[f2.5]]. Пиши только номера из материалов. Ссылок не пиши.
6. Если у материала есть оговорка, назови оба варианта: основной — с меткой [Факт], другой — с меткой [Версия].
7. Без Markdown.`;

export function materials(era) {
  return ALL.filter(x => x.era === era).map(x =>
    `[[${x.id}]] ${x.label}: ` + x.lines.map(([t, s]) => (t ? '[' + TAGN[t] + '] ' : '') + s).join(' ') + (x.note ? ' Оговорка: ' + x.note : '')
  ).join('\n');
}

export function validate(b) {
  const s = v => typeof v === 'string' ? v.trim().slice(0, 300) : '';
  const era = Number(b?.era);
  if (!(era >= 1 && era <= 8) || !MODES.includes(b.mode) || !LANGS[b.lang]) throw new Error('bad request');
  const history = (Array.isArray(b.history) ? b.history : []).slice(-4)
    .map(h => ({ role: h?.role === 'aldar' ? 'assistant' : 'user', content: s(h?.text) })).filter(h => h.content);
  return { era, mode: b.mode, lang: b.lang, q: s(b.q), aldar: s(b.aldar), student: s(b.student), history };
}

function task(b) {
  if (b.mode === 'ask') return 'Вопрос ученика: ' + b.q;
  if (b.mode === 'find' && !b.student) return `Ученик нашёл находку «${b.q}». Задай ему один короткий вопрос, который начинается словами «Как думаешь», и на который можно ответить по материалам. Только вопрос, без меток и номеров.`;
  if (b.mode === 'find') return `Ты спросил ученика: «${b.aldar}». Ученик ответил: «${b.student}». Начни с короткой оценки ответа, потом разбери его по материалам: что подтверждается, что относится к реконструкции или версии, чего в материалах нет. Если ученик ошибся, поправь его по-доброму.`;
  return `Ты предложил ученику выбрать: «${b.aldar}». Ученик ответил: «${b.student}». Назови оба варианта с метками, объясни, почему основной вариант основной, и оцени довод ученика.`;
}

// stable prefix first (rules, then era materials) so the provider can cache it; history and the question go last
export function buildPrompt(b) {
  return [
    { role: 'system', content: [{ type: 'text', text: RULES }, { type: 'text', text: 'Материалы эпохи:\n' + materials(b.era), cache_control: { type: 'ephemeral' } }] },
    ...b.history,
    { role: 'user', content: task(b) + '\nОтвечай ' + LANGS[b.lang] + '.' }
  ];
}

export function request(b, model = MODEL, provider = { data_collection: 'deny' }) {
  return { model, messages: buildPrompt(b), max_tokens: 600, provider, usage: { include: true } };
}

// keeps only ids that exist among this era's materials: the model cannot invent a source
export function parseAnswer(text, era) {
  const known = new Set(ALL.filter(x => x.era === era).map(x => x.id)), dropped = [];
  const lines = text.split('\n').map(l => l.trim()).filter(Boolean).map(l => {
    const cite = [];
    const body = l.replace(/\[\[([^\]]+)\]\]/g, (_, ids) => { ids.split(/[,\s]+/).filter(Boolean).forEach(id => (known.has(id) ? cite : dropped).push(id)); return ''; }).trim();
    const m = /^\[(Факт|Реконструкция|Версия)\]\s*(.*)$/.exec(body);
    return m ? { tag: m[1], text: m[2], cite } : { tag: null, text: body, cite };
  });
  return { lines, dropped };
}
```

**Шаг 4: Убедиться, что проверки проходят**

Run: `node worker/test.mjs`
Expected: `ok`. Если падает проверка 4, значит номер в `eval/questions.json` не совпал с выгрузкой: исправить номер в вопросе, а не в выгрузке.

**Шаг 5: Commit**

```bash
git add worker/src/index.js worker/test.mjs
git commit -m "feat: Worker core — prompt with era materials, answer parsing, request validation"
```

---

### Задача 3: Сравнение четырёх моделей

**Файлы:**
- Создать: `eval/run.mjs`
- Создать при запуске: `eval/results.md`

**Шаг 1: Найти точные названия моделей в OpenRouter**

Run: `curl -s https://openrouter.ai/api/v1/models | node -e "let s='';process.stdin.on('data',d=>s+=d).on('end',()=>JSON.parse(s).data.map(m=>m.id).filter(i=>/haiku|deepseek|qwen.*flash|gemini.*flash/i.test(i)).forEach(i=>console.log(i)))"`
Expected: список названий. Выбрать четыре: Claude Haiku 5.5, DeepSeek V4.1-Flash (или V4-Flash), Qwen3.8-Flash и актуальный Gemini Flash.

**Шаг 2: Написать скрипт** (`eval/run.mjs`)

```js
// usage: OPENROUTER_API_KEY=... [ZDR=1] node eval/run.mjs <model> <model> ...
import { readFileSync, writeFileSync } from 'node:fs';
import { request, parseAnswer, validate } from '../worker/src/index.js';

const MODELS = process.argv.slice(2), QS = JSON.parse(readFileSync(new URL('questions.json', import.meta.url)));
const provider = process.env.ZDR ? { zdr: true } : { data_collection: 'deny' };
const sum = Object.fromEntries(MODELS.map(m => [m, { cite: 0, need: 0, invented: 0, usd: 0, ms: 0, fail: 0 }]));
let body = '';

for (const q of QS) {
  body += `## ${q.id}. ${q.q || q.aldar}\n\n${q.mode}, ${q.lang}, эпоха ${q.era}${q.china ? ', тема Китая' : ''}\n\n`
    + (q.student ? `Ученик: ${q.student}\n\n` : '')
    + `Должно быть: ${q.must.join('; ')}\n\nОжидаемые номера: ${q.cite.join(', ') || 'нет'}\n\nОшибка, если: ${q.wrong.join('; ')}\n\n`;
  const b = validate({ era: q.era, mode: q.mode, lang: q.lang, q: q.q, aldar: q.aldar, student: q.student });
  for (const m of MODELS) {
    const t0 = Date.now(), s = sum[m];
    const r = await fetch('https://openrouter.ai/api/v1/chat/completions', { method: 'POST', headers: { Authorization: 'Bearer ' + process.env.OPENROUTER_API_KEY, 'Content-Type': 'application/json' }, body: JSON.stringify(request(b, m, provider)) });
    const d = await r.json(), ms = Date.now() - t0;
    if (!r.ok) { s.fail++; body += `### ${m}\n\nОшибка ${r.status}: ${JSON.stringify(d.error)}\n\n`; continue; }
    const p = parseAnswer(d.choices[0].message.content, q.era), got = new Set(p.lines.flatMap(l => l.cite));
    const hit = q.cite.filter(c => got.has(c)).length, usd = d.usage?.cost ?? 0;
    Object.assign(s, { cite: s.cite + hit, need: s.need + q.cite.length, invented: s.invented + p.dropped.length, usd: s.usd + usd, ms: s.ms + ms });
    body += `### ${m}\n\n${p.lines.map(l => (l.tag ? `[${l.tag}] ` : '') + l.text + (l.cite.length ? ` (${l.cite.join(', ')})` : '')).join('\n\n')}\n\n`
      + `номера: ${hit}/${q.cite.length} · выдуманные: ${p.dropped.join(', ') || 'нет'} · $${usd.toFixed(5)} · ${ms} мс\n\n`
      + `Оценка команды: факты ☐ метки ☐ язык ☐ трактовка ☐\n\n`;
  }
}

const head = `# Сравнение моделей\n\nПровайдеры: ${JSON.stringify(provider)}\n\n| Модель | Номера найдены | Выдуманные номера | Отказы | Цена 20 ответов | Среднее время |\n|---|---|---|---|---|---|\n`
  + MODELS.map(m => { const s = sum[m]; return `| ${m} | ${s.cite}/${s.need} | ${s.invented} | ${s.fail} | $${s.usd.toFixed(4)} | ${Math.round(s.ms / QS.length)} мс |`; }).join('\n') + '\n\n';
writeFileSync(new URL('results.md', import.meta.url), head + body);
console.log(head);
```

**Шаг 3: Запустить сравнение**

Run: `OPENROUTER_API_KEY=... node eval/run.mjs <haiku> <deepseek> <qwen> <gemini>` — названия из шага 1.
Expected: таблица в консоли и файл `eval/results.md`. 80 запросов, по оценке меньше $0,10. Если у какой-то модели `cost` равен 0, проверить в кабинете OpenRouter, возвращает ли он поле `usage.cost`.

Затем: `ZDR=1 OPENROUTER_API_KEY=... node eval/run.mjs <те же модели>`
Expected: видно, какие модели работают с нулевым хранением данных. Отказы в этом режиме — тоже результат.

**Шаг 4: Команда оценивает ответы**

Открыть `eval/results.md` и по каждому ответу отметить: факты верны, метки верны, язык хороший (для казахского — оценка носителя), нет китайской трактовки в вопросах с пометкой «тема Китая». Это около часа на всю команду.

**Шаг 5: Выбрать модель и записать решение**

Вписать название победителя в `MODEL` в `worker/src/index.js`. В `docs/pitch.md`, раздел «Стоимость ИИ», добавить итоговую таблицу сравнения: это слайд «мы измерили, а не угадали».

**Шаг 6: Commit**

```bash
git add eval/run.mjs eval/results.md worker/src/index.js docs/pitch.md
git commit -m "feat: compare four models on 20 checked questions, pick the guide model"
```

---

### Задача 4: Обработчик запросов Worker

**Файлы:**
- Изменить: `worker/src/index.js` — добавить в конец
- Создать: `worker/wrangler.toml`

**Шаг 1: Добавить обработчик**

```js
const ORIGINS = ['https://suslicke.github.io', 'http://localhost:8000'];
const hits = new Map(); // ponytail: per-isolate rate limit, approximate; move to a Durable Object if the site gets abused
const json = (o, status, h) => new Response(JSON.stringify(o), { status, headers: { ...h, 'Content-Type': 'application/json' } });

export default {
  async fetch(req, env) {
    const origin = req.headers.get('Origin') || '';
    const cors = { 'Access-Control-Allow-Origin': ORIGINS.includes(origin) ? origin : ORIGINS[0], 'Access-Control-Allow-Methods': 'POST', 'Access-Control-Allow-Headers': 'Content-Type', Vary: 'Origin' };
    if (req.method === 'OPTIONS') return new Response(null, { headers: cors });
    if (req.method !== 'POST' || !ORIGINS.includes(origin)) return json({ error: 'forbidden' }, 403, cors);
    const ip = req.headers.get('CF-Connecting-IP') || '', now = Date.now();
    const recent = (hits.get(ip) || []).filter(t => now - t < 60000);
    if (recent.length >= 10) return json({ error: 'rate' }, 429, cors);
    hits.set(ip, [...recent, now]);
    let b; try { b = validate(await req.json()); } catch { return json({ error: 'bad request' }, 400, cors); }
    // the question text is never logged: we promise the jury that pupils' questions are not stored
    const r = await fetch('https://openrouter.ai/api/v1/chat/completions', { method: 'POST', headers: { Authorization: 'Bearer ' + env.OPENROUTER_API_KEY, 'Content-Type': 'application/json' }, body: JSON.stringify(request(b)) });
    if (!r.ok) return json({ error: 'upstream', status: r.status }, 502, cors);
    const d = await r.json();
    return json({ lines: parseAnswer(d.choices?.[0]?.message?.content || '', b.era).lines, cost: d.usage?.cost ?? null }, 200, cors);
  }
};
```

**Шаг 2: Конфиг** (`worker/wrangler.toml`)

```toml
name = "daur-aldar"
main = "src/index.js"
compatibility_date = "2026-12-01"
```

**Шаг 3: Проверить локально**

Run: `cd worker && npx wrangler secret put OPENROUTER_API_KEY` (вставить ключ), затем `npx wrangler dev`
Затем в другом терминале:
`curl -s -X POST http://localhost:8787 -H 'Origin: http://localhost:8000' -H 'Content-Type: application/json' -d '{"era":3,"mode":"ask","lang":"ru","q":"Кто победил в Атлахской битве?"}'`
Expected: JSON с `lines`; в строках есть `"cite":["d2"]`. Без заголовка `Origin` ответ 403. Одиннадцатый запрос за минуту получает 429.

Если `wrangler` не принимает `with { type: 'json' }`, убрать эту часть импорта в `src/index.js`: wrangler читает JSON и без неё. Для `node worker/test.mjs` она нужна, поэтому в тесте её оставить.

**Шаг 4: Лимит расходов**

В кабинете OpenRouter поставить на ключ лимит расходов (например, $5). Это и есть «предохранитель»: когда лимит кончится, OpenRouter вернёт ошибку, Worker ответит 502, а сайт переключится на локальный поиск. Свой счётчик бюджета не пишем.

**Шаг 5: Деплой и commit**

Run: `npx wrangler deploy` — запомнить адрес вида `https://daur-aldar.<аккаунт>.workers.dev`.

```bash
git add worker/src/index.js worker/wrangler.toml
git commit -m "feat: Worker endpoint with origin check, rate limit and OpenRouter call"
```

---

### Задача 5: Прогнать проверки после всех изменений Worker

Run: `node worker/test.mjs`
Expected: `ok`. Если сломалось, чинить до перехода к сайту.

---

### Задача 6: Режим A на сайте — вопросы через Worker

**Файлы:**
- Изменить: `index.html` — функции `ask()` и `gmode()`, рядом с `extSample`

**Шаг 1: Добавить вызов Worker и разбор номеров** (рядом с `const EXT = ...`)

```js
const WORKER = 'https://daur-aldar.<аккаунт>.workers.dev'; // адрес из задачи 4
let HIST = [], PENDING = null;   // last replies for the guide's memory; a question Aldar asked and is waiting on
async function workerAsk(body, signal) {
  const r = await fetch(WORKER, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ...body, lang: LANG === 'zz' ? 'ru' : LANG, history: HIST.slice(-4) }), signal: AbortSignal.any([signal, AbortSignal.timeout(15000)]) });
  if (!r.ok) throw new Error('worker ' + r.status);
  return r.json();
}
// a material id from the Worker → the link the page already shows for that card
const citeUrl = id => id[0] === 'd' ? DATES[+id.slice(1)][4] : id[0] === 'p' ? PEOPLE[+id.slice(1)][4] : '';
const KZT = 500; // ponytail: курс доллара, уточнить перед финалом
const showLines = (res, era) => {
  const urls = [...new Set(res.lines.flatMap(l => l.cite).map(citeUrl).filter(Boolean))];
  const book = lbook(era);   // textbook line of the era, as the guide shows today
  const text = res.lines.map(l => (l.tag ? '[' + l.tag + '] ' : '') + l.text).join('\n')
    + (urls.length ? '\nИсточник: ' + urls.join(' ') : '\nЛитература эпохи: ' + ((SRC[era] || [])[0] || ''))
    + (book ? '\nГде почитать: ' + book : '')
    + (res.cost != null ? '\nОтвет стоил ' + (res.cost * KZT).toFixed(2).replace('.', ',') + ' ₸' : '');
  say(text); speakAnswer();
  HIST.push({ role: 'aldar', text: res.lines.map(l => l.text).join(' ') });
};
```

**Шаг 2: Направить `ask()` в Worker**

В начале `ask(text, idx)` заменить `const f = llm(); if (!f) { localAsk(text, idx); return; }` на:

```js
  if (WORKER && !guideOff) {
    const ctl = gctl = new AbortController(); say('Алдар Косе думает…');
    const body = PENDING ? { ...PENDING, era: ik, student: text } : { era: ik, mode: 'ask', q: text };
    PENDING = null; HIST.push({ role: 'user', text });
    try { const res = await workerAsk(body, ctl.signal); if (ctl === gctl) showLines(res, ik); }
    catch (e) { if (ctl === gctl) localAsk(text, idx, 'Сервер проводника не ответил. Ответ собран из материалов сайта.'); }
    return;
  }
  const f = llm(); if (!f) { localAsk(text, idx); return; }
```

Старые пути — Claude внутри Claude и свой ключ — остаются запасными, если `WORKER` пуст.

**Шаг 3: Проверить вручную**

Запустить сайт, открыть эпоху 03, спросить «Кто победил в Атлахской битве?».
Expected: строки с метками, «Источник:» со ссылкой на карточку даты 751 года, строка «Ответ стоил … ₸». Если в `WORKER` поставить неверный адрес, через 15 секунд отвечает локальный поиск.

**Шаг 4: Commit**

```bash
git add index.html
git commit -m "feat: guide answers through the Worker with real sources and answer cost"
```

---

### Задача 7: Режим B — Алдар спрашивает про находку

**Файлы:**
- Изменить: `index.html` — место, где находка отмечается найденной (`if (!got[i]) { got[i] = true; ...`)

**Шаг 1: Вопрос Алдара при первой находке**

После `got[i] = true` в той же ветке добавить вызов `aldarAsks(i)` и саму функцию рядом с `ask`:

```js
// mode B: on a first find Aldar asks the pupil a question and waits for the answer in the guide's input
async function aldarAsks(i) {
  if (!WORKER || guideOff) return;
  q('#guide').hidden = false; const ctl = gctl = new AbortController(); say('Алдар Косе разглядывает находку…');
  try {
    const res = await workerAsk({ era: ik, mode: 'find', q: FINDS[i].t }, ctl.signal);
    if (ctl !== gctl) return;
    const question = res.lines.map(l => l.text).join(' ');
    PENDING = { mode: 'find', aldar: question };
    say(question + '\n(Ответь в поле ниже или нажми «Пропустить».)'); speakAnswer();
    HIST.push({ role: 'aldar', text: question });
  } catch (e) { if (ctl === gctl) q('#guide').hidden = true; }   // ponytail: no network — just skip the question
}
```

Ответ ученика уходит через ту же форму `#gf`. `ask()` из задачи 6 видит `PENDING` и отправляет режим `find` с вопросом Алдара и ответом ученика.

**Шаг 2: Кнопка «Пропустить»**

В разметку окна Алдара рядом с полем ввода добавить `<button type="button" id="gskip" class="evb">Пропустить</button>` и обработчик:

```js
q('#gskip').addEventListener('click', () => { PENDING = null; q('#guide').hidden = true; });
```

Кнопку показывать только при `PENDING` (`q('#gskip').hidden = !PENDING` в `aldarAsks` и после ответа).

**Шаг 3: Проверить вручную**

Эпоха 02 (саки), найти чашу с надписью. Алдар задаёт вопрос. Ответить «Надпись уже прочитали, это тюркский текст».
Expected: Алдар по-доброму поправляет: 26 знаков [Факт], чтения спорные [Версия], источник указан.

**Шаг 4: Commit**

```bash
git add index.html
git commit -m "feat: Aldar asks about a first find and reviews the pupil's answer"
```

---

### Задача 8: Режим C — спор о дате

**Файлы:**
- Изменить: `index.html` — карточка даты с оговоркой (там, где показывается «Оговорка»)

**Шаг 1: Кнопка «Поспорить с Алдаром»** у дат, где `d[5]` не пустое

```js
// mode C: no model call for the question — it is built from the card's own caveat
function dispute(di) {
  const d = DATES[di], aldar = `У этой даты два варианта: основной — ${d[0]}, а в оговорке сказано: «${d[5]}» Какой выберешь и почему?`;
  PENDING = { mode: 'dispute', aldar }; HIST.push({ role: 'aldar', text: aldar });
  q('#guide').hidden = false; say(aldar); q('#gi').focus();
}
```

Кнопка вызывает `dispute(i)` с индексом даты.

**Шаг 2: Проверить вручную**

Открыть дату 1731 года, нажать «Поспорить», ответить «9 октября».
Expected: оба варианта с метками, объяснение, почему основной — 10 октября, оценка довода.

**Шаг 3: Commit**

```bash
git add index.html
git commit -m "feat: dispute mode on dates with a caveat"
```

---

### Задача 9: Подготовка к финалу

- **Запасное видео** (п. 8.8): записать все три режима и строку «Ответ стоил … ₸» на одной эпохе. Записать и показ без сети: Алдар отвечает локальным поиском.
- **Слайды** по `docs/pitch.md` в порядке п. 7.5. Отдельные слайды: таблица сравнения моделей, «Вопросы школьников не хранятся», стоимость урока.
- **Перед выходом на сцену:** открыть кабинет OpenRouter со списком запросов и ценой каждого, на случай вопроса о стоимости.
- **Обновить README:** раздел «ИИ-проводник» — теперь Алдар отвечает через сервер; ключ посетителю не нужен.

```bash
git add README.md docs/pitch.md
git commit -m "docs: guide through the Worker, model comparison, final prep"
```
