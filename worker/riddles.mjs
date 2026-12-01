// Aldar's riddles (жұмбақ) are written ahead of time: a riddle depends only on its answer's card, and the cards do
// not change. One request per era and language writes two riddles for each find; every riddle is checked the way
// the server checks answers. The site then shows a riddle at once and for free; the live model is kept for the
// question after the riddle is solved and for grading the pupil's answer.
//   OPENROUTER_API_KEY=$(cat ~/.openrouter_key) [ERAS=2] [LANGS=ru] node worker/riddles.mjs
// Result: riddles.json at the repo root, { lang: { findId: [riddle, …] } } — read it before the final.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { MODEL, strayNumbers } from './src/core.js';

const C = JSON.parse(readFileSync(new URL('./corpus.json', import.meta.url)));
const I18N = JSON.parse(readFileSync(new URL('../i18n.json', import.meta.url)));
const OUT = new URL('../riddles.json', import.meta.url);
const SAY = { ru: 'Пиши только по-русски.', kk: 'Жұмбақтарды тек қазақ тілінде жаз.', en: 'Write in English only.' };
const eras = (process.env.ERAS || '1,2,3,4,5,6,7,8').split(',').map(Number);
const langs = (process.env.LANGS || 'ru,kk,en').split(',');
const bank = existsSync(OUT) ? JSON.parse(readFileSync(OUT)) : {};

// a riddle must not name its answer: the first word of the find's name in that language, any ending («посуда», «посуды»)
const stem = (label, lang) => {
  const ws = ((lang === 'ru' ? label : I18N[lang]?.[label]) || label).toLowerCase().split(/[^\p{L}]+/u).filter(Boolean);
  const w = ws.find(x => x.length > 3) || ws[0] || '';   // «The newspaper…»: not «the»
  return w.slice(0, Math.max(4, w.length - 2));
};

let spent = 0;
for (const era of eras) for (const lang of langs) {
  const finds = C.finds.filter(f => f.era === era), cards = finds.map(f => `${f.id} «${f.label}»: ${f.lines.map(l => l[1]).join(' ')}`).join('\n');
  const body = {
    model: MODEL, provider: { data_collection: 'deny' }, reasoning: { max_tokens: 1024, exclude: true }, max_tokens: 5000, usage: { include: true },
    messages: [
      { role: 'system', content: 'Ты — Алдар Косе, хитрец из казахских сказок, и сочиняешь жұмбақ — загадки для школьников. Опирайся только на карточки находок ниже, не придумывай деталей.\n\n' + cards },
      { role: 'user', content: `Для каждой находки сочини 2 разные короткие загадки. Загадка описывает находку по её карточке, но не называет её и не использует слов из её названия. Одно-два коротких предложения, последнее — весёлый призыв найти её в сцене. Формат — по строке на загадку: номер | загадка. Без Markdown и пустых строк. ${SAY[lang]}` }
    ]
  };
  const r = await fetch('https://openrouter.ai/api/v1/chat/completions', { method: 'POST', headers: { Authorization: 'Bearer ' + process.env.OPENROUTER_API_KEY, 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const d = await r.json();
  if (!d.choices) { console.log(`era ${era} ${lang}: ${r.status} ${JSON.stringify(d).slice(0, 200)}`); continue; }
  spent += d.usage?.cost || 0;
  const got = {}, rejected = [];
  for (const line of d.choices[0].message.content.split('\n')) {
    const m = /^[\s*\-•\d.)]*\**\[?(f\d\.\d+)\]?\**\s*[|:—–-]\s*(.+?)\s*$/.exec(line); if (!m) continue;   // «f2.1 | …», «**f2.1**: …», «- f2.1 — …»
    const f = finds.find(x => x.id === m[1]), t = m[2];
    if (!f || t.toLowerCase().includes(stem(f.label, lang)) || strayNumbers(t, cards).length) { rejected.push(line.trim()); continue; }
    (got[f.id] ||= []).push(t);
  }
  bank[lang] ||= {};
  for (const f of finds) bank[lang][f.id] = (got[f.id] || bank[lang][f.id] || []).slice(0, 2);   // a rerun keeps old riddles where it got none
  const missing = finds.filter(f => !got[f.id]).map(f => f.id);
  if (missing.length === finds.length) console.log('  raw: ' + d.choices[0].message.content.split('\n').slice(0, 3).join(' ⏎ ').slice(0, 300));
  console.log(`era ${era} ${lang}: ${Object.values(got).flat().length} riddles${missing.length ? ', no riddle for ' + missing.join(' ') : ''}${rejected.length ? '\n  rejected: ' + rejected.join('\n  rejected: ') : ''}`);
}
writeFileSync(OUT, JSON.stringify(bank));
console.log('cost $' + spent.toFixed(4));
