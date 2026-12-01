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
