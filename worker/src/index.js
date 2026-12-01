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

// the guide reasons only where it grades a pupil (modes B and C); plain questions go without reasoning: cheaper and faster.
// ponytail: max_tokens mostly caps reasoning; on Anthropic models it must stay above the 1024-token reasoning minimum
export function request(b, model = MODEL, provider = { data_collection: 'deny' }) {
  // a hard token budget, not an effort level: some models (Qwen) ignore effort and reason until max_tokens runs out
  const reasoning = b.mode === 'ask' ? { effort: 'none', exclude: true } : { max_tokens: 1024, exclude: true };
  return { model, messages: buildPrompt(b), max_tokens: 2000, reasoning, provider, usage: { include: true } };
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
