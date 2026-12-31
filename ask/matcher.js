// مطابقة السؤال ببنود الكود: تطبيع عربي، تجذيع خفيف، ثم ترتيب الصفحات.
// لا يستخدم أي خدمة خارجية: يعمل داخل المتصفح على النص المستخرج من الكود.

const STOP = new Set('من في على عن الى ان ال التي الذي هذا هذه ما لا مع او ثم قد كان كل بين عند كما هو هي بعد قبل حتى اي به بها له لها ومن وفي وعلى وهو وهي غير ذات ذو'.split(' '));

// مرادفات الكلام المصري مع مصطلحات الكود (توسيع استرجاع فقط، بوزن أقل)
const SYN = {
  'اقل': ['ادني'], 'اقلل': ['ادني'], 'ادني': ['اقل'],
  'مسموح': ['ادني', 'يجوز', 'يجب'], 'ينفع': ['يجوز', 'ادني'],
  'امتي': ['مواعيد', 'وقت'], 'ميعاد': ['مواعيد', 'وقت'], 'مواعيد': ['وقت'],
  'اشيل': ['فك'], 'افك': ['فك'], 'فك': ['شده'], 'شده': ['فك', 'شدات'], 'شدات': ['شده'],
  'ازاي': ['طريقه', 'يجب'], 'كيف': ['طريقه'], 'عايز': ['يجب'], 'محتاج': ['يجب'],
  'مقاس': ['بعد', 'مقاس'], 'حجم': ['بعد'],
  'حديد': ['تسليح', 'صلب'], 'تسليح': ['حديد'], 'اسياخ': ['سيخ'],
  'خرسانه': ['خرسان'], 'خرسانه': ['خرسان'],
  'اعمده': ['عمود'], 'عمود': ['اعمده'],
  'اساسات': ['قواعد', 'اساس'], 'قواعد': ['اساس'],
  'متاخر': ['تاخر'], 'اتاخر': ['تاخر'], 'تاخير': ['تاخر'],
  'منسوب': ['منسوب', 'مناسيب', 'روبير'], 'ميزان': ['ميزان', 'موازين', 'معايره'], 'صب': ['صب', 'صبه'],
  'فرمونه': ['شده', 'شدات', 'فرم'], 'فورم': ['شده', 'فرم'], 'شده': ['فرم', 'شدات', 'فك'],
  'كمره': ['كمرات', 'بيم'], 'بيم': ['كمره', 'كمرات'], 'كمرات': ['كمره'],
  'باكيه': ['بلاطه', 'سقف'], 'سقف': ['بلاطه'], 'بلاطه': ['سقف', 'بلاطات'],
  'كفر': ['غطاء'], 'غطاء': ['كفر'], 'بسكوته': ['كرسي', 'كراسي'], 'كرسي': ['كراسي', 'بسكوته'],
  'ركنه': ['زاويه', 'ركن'], 'زاويه': ['ركن'], 'بايظ': ['تالف', 'صدا', 'شروخ'],
  'واقفه': ['تاخر', 'شك'], 'متاخره': ['تاخر'], 'شكاره': ['اسمنت', 'شيكاره'],
  'رتبه': ['رتب', 'مقاومه'], 'العربيه': ['خلطه', 'خرسانه'], 'مظبوط': ['مسافات', 'رص', 'تثبيت'], 'مضبوط': ['مسافات', 'رص'], 'هبوط': ['هبوط', 'قوام'], 'قوام': ['هبوط', 'تشغيليه'],
};

const SUF = ['ات', 'ون', 'ين', 'ان', 'ها', 'هم', 'ية', 'يه', 'ه', 'ي', 'ا'];
const PREF = ['وال', 'بال', 'كال', 'فال', 'لل', 'ال', 'و', 'ف', 'ب', 'ل', 'ك'];

export function norm(s) {
  s = (s || '').normalize('NFKC');
  s = s.replace(/[\u064B-\u0652\u0670\u0640]/g, '');
  s = s.replace(/[أإآ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').replace(/ؤ/g, 'و').replace(/ئ/g, 'ي');
  s = s.replace(/[^\w\u0600-\u06FF]+/g, ' ');
  return s.replace(/\s+/g, ' ').trim();
}

export function stem(t) {
  t = t.replace(/(.)\1{2,}/g, '$1$1');
  let changed = true;
  while (changed) {
    changed = false;
    for (const p of PREF) {
      if (t.startsWith(p) && t.length - p.length >= 3) { t = t.slice(p.length); changed = true; break; }
    }
  }
  for (const s of SUF) {
    if (t.length - s.length >= 3 && t.endsWith(s)) { t = t.slice(0, -s.length); break; }
  }
  return t;
}

const SYNS = {};
export function synOf(t) {
  if (!Object.keys(SYNS).length) {
    for (const k of Object.keys(SYN)) {
      const ks = stem(norm(k));
      SYNS[ks] = (SYNS[ks] || []).concat(SYN[k].map((x) => stem(norm(x))));
    }
  }
  return SYNS[stem(norm(t))] || [];
}

export function tokens(text) {
  return norm(text).split(' ').filter(t => t.length > 2 && !STOP.has(t)).map(stem);
}

// توسيع السؤال بمرادفات الكود: ترجع أزواج [كلمة، وزن]
export function expand(text) {
  const out = new Map();
  for (const t of tokens(text)) {
    out.set(t, Math.max(out.get(t) || 0, 1));
    for (const s of synOf(t)) out.set(stem(s), Math.max(out.get(stem(s)) || 0, 0.55));
  }
  return out;
}

// بناء إحصاءات المستندات مرة واحدة بعد تحميل النص
export function buildIndex(code) {
  const pages = Object.keys(code);
  const df = new Map();
  const toks = {};
  for (const p of pages) {
    const set = new Set(tokens(code[p]));
    toks[p] = set;
    for (const t of set) df.set(t, (df.get(t) || 0) + 1);
  }
  return { pages, df, toks, n: pages.length, norm: code };
}

const idf = (idx, t) => Math.log(idx.n / (idx.df.get(t) || idx.n));

// يرجع أفضل الصفحات لسؤال، مع درجة لكل صفحة
export function rank(idx, question, limit = 3) {
  const qmap = expand(question);
  const qt = [...qmap.keys()];
  if (!qt.length) return [];
  const qn = norm(question);
  const qwords = qn.split(' ').filter(w => w.length > 2);
  const bigrams = [];
  for (let i = 0; i + 1 < qwords.length; i++) bigrams.push(qwords[i] + ' ' + qwords[i + 1]);
  const out = [];
  for (const p of idx.pages) {
    const raw = idx.norm[p] || '';
    if (raw.length < 400) continue;                 // أغلفة وصفحات فارغة
    const set = idx.toks[p];
    let hit = 0, total = 0;
    for (const t of qt) {
      const w = idf(idx, t) * (qmap.get(t) || 1);
      total += w;
      if (set.has(t)) { hit += w; continue; }
      // مطابقة بادئة: الكلمة أو جذرها بداية كلمة في الصفحة (يتحمّل أخطاء الـOCR)
      if (t.length >= 3) {
        for (const x of set) {
          if (x.startsWith(t) || t.startsWith(x)) { hit += w * 0.72; break; }
        }
      }
    }
    if (!hit) continue;
    let s = hit / Math.sqrt(Math.max(1, raw.length / 900));
    const text = norm(raw);
    for (const b of bigrams) if (text.includes(b)) s += 0.8;
    if (hit >= total * 0.999) s *= 1.35;
    out.push({ page: Number(p), score: s });
  }
  out.sort((a, b) => b.score - a.score);
  return out.slice(0, limit);
}

// مقتطف قصير حول أول كلمة من السؤال، لعرضه مع «أقرب بند»
export function snippet(text, question, span = 160) {
  const t = norm(text);
  const q = tokens(question)[0];
  let i = q ? t.indexOf(q) : -1;
  if (i < 0) i = 0;
  const start = Math.max(0, i - Math.floor(span / 3));
  return t.slice(start, start + span);
}
