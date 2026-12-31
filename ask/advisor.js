/* =====================================================================
   askAdvisor — نقطة الاتصال الوحيدة بمحرك الإجابات.
   ---------------------------------------------------------------------
   المحرك كله بيشتغل في المتصفح: مفيش سيرفر، مفيش خدمة مدفوعة، مفيش مفتاح.
   الترتيب:
     1) موضوع مُجهّز (topics.json) مطابق للسؤال → إجابة من بند الكود + رسم مولّد.
     2) مفيش موضوع → بحث في نص الكود المستخرج (code-text.json) وإرجاع أقرب بند.
     3) مفيش أي حاجة → الصفحة بتقول بصراحة إن الكود مش بيغطي السؤال.
   الأرقام كلها متحررة من صورة الصفحة نفسها، مش من OCR، ومكتوب معاها رقم
   الصفحة والبند في sources عشان تتراجع.

   input : { question: string, files: Array<File> }
   output: { text: string, figures?: string[], sources?: Array<object>, note?: string }
   ===================================================================== */

const NOT_COVERED_TEXT =
  'مفيش عندي إجابة مُراجَعة للسؤال ده لسه. جرّب تصيغه بنوع العنصر + المشكلة اللي في الموقع (مثال: أعمدة — الغطاء، كمرات — فك الشدة) وأنا أدور.';

let topicsP = null;
let figuresP = null;
let matcherP = null;
let indexP = null;

const BUILD = (() => {
  try {
    const m = (document.querySelector('meta[name="build"]') || {}).content;
    if (m) return m;
  } catch (e) {}
  return (location.search.match(/v=([^&]+)/) || [])[1] || '';
})();
const loadJSON = (url) => fetch(url + (BUILD ? (url.includes('?') ? '&' : '?') + 'v=' + encodeURIComponent(BUILD) : '')).then((r) => {
  if (!r.ok) throw new Error('failed ' + url);
  return r.json();
});

function topics() {
  if (!topicsP) topicsP = loadJSON('./data/topics.json').catch(() => ({ topics: [] }));
  return topicsP;
}

function figures() {
  if (!figuresP) figuresP = loadJSON('./data/figures.json').catch(() => ({}));
  return figuresP;
}

async function matcher() {
  if (!matcherP) matcherP = import('./matcher.js?v=' + encodeURIComponent(BUILD));
  return matcherP;
}

async function codeIndex(m) {
  if (!indexP) {
    indexP = loadJSON('./data/code-text.json').then((code) => m.buildIndex(code));
  }
  return indexP;
}

const normQ = (s) => (s || '')
  .replace(/[\u064B-\u0652\u0670\u0640]/g, '')
  .replace(/[أإآ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه')
  .toLowerCase();

function hits(question, groups, stems) {
  const q = normQ(question);
  if (!stems) stems = new Set(q.split(' '));
  const has = (k) => {
    const kk = normQ(k);
    if (q.includes(kk)) return true;
    for (const t of stems) if (t === kk || (kk.length >= 3 && !kk.includes(' ') && t.startsWith(kk)) || (t.length >= 3 && !kk.includes(' ') && kk.startsWith(t))) return true;
    return false;
  };
  return groups.every((g) => g.some(has));
}

function numNorm(s) {
  return String(s)
    .replace(/[\u0660-\u0669]/g, (d) => String(d.charCodeAt(0) - 0x0660))
    .replace(/[\u06F0-\u06F9]/g, (d) => String(d.charCodeAt(0) - 0x06F0))
    .replace(/[\u066B]/g, '.')
    .replace(/[\u066C]/g, '');
}

export const ENGINE_READY = true;

export async function askAdvisor({ question, files } = {}) {
  const q = (question || '').trim();
  if (!q) return { text: NOT_COVERED_TEXT, sources: [] };

  const t = await topics();
  let stems = null, M = null;
  try {
    M = await matcher();
    stems = new Set();
    for (const w of normQ(q).split(' ')) {
      stems.add(w);
      for (const s of M.synOf(w)) stems.add(s);
      for (const s of M.tokens(w)) stems.add(s);
    }
  } catch (e) { /* البحث مش متاح */ }
  // رقم معادلة أو جدول صريح في السؤال → الموضوع بتاعه مباشرة
  const qn = numNorm(normQ(q));
  let numPick = null, numBest = 0;
  for (const x of (t.topics || [])) {
    for (const a of (x.num || [])) {
      const an = numNorm(normQ(a));
      if (!an || an.length <= numBest) continue;
      const re = new RegExp('(^|[^0-9])' + an.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '($|[^0-9])');
      if (re.test(qn)) { numBest = an.length; numPick = x; }
    }
  }

  const strong = numPick || (t.topics || []).find((x) => x.match && hits(q, x.match, stems));
  let weak = strong || (t.topics || []).find((x) => x.match_weak && hits(q, x.match_weak, stems));
  if (!weak && stems) {
    // مطابقة جزئية: موضوع تتوفر فيه مجموعتان من كلماته على الأقل
    let bestT = null, bestN = 0;
    for (const x of (t.topics || [])) {
      const gs = x.match || [];
      const n = gs.filter((g) => g.some((k) => {
        const kk = normQ(k);
        if (normQ(q).includes(kk)) return true;
        for (const st of stems) if (st === kk || (kk.length >= 3 && !kk.includes(' ') && st.startsWith(kk)) || (st.length >= 3 && !kk.includes(' ') && kk.startsWith(st))) return true;
        return false;
      })).length;
      if (n > bestN) { bestN = n; bestT = x; }
    }
    if (bestN >= 2) weak = bestT;
  }

  if (weak) {
    const figs = await figures();
    const svg = figs[weak.figure_key || (weak.figure + ':1:gt')];
    return {
      text: (weak.answer_ar || []).join('\n'),
      figures: svg ? [svg] : [],
      sources: weak.sources || [],
      note: weak.note_ar || ((strong && !numPick) ? undefined : 'جاوبت على أساس إنك بتسأل عن الأعمدة. لو تقصد عنصر تاني قولي.'),
    };
  }

  // مفيش موضوع مُجهّز → أقرب بند من نص الكود
  try {
    const m = M || (await matcher());
    const idx = await codeIndex(m);
    const best = m.rank(idx, q, 1)[0];
    if (best && best.score > 4) {
      return {
        text: 'أقرب حاجة في الكود لسؤالك صفحة ' + best.page + ' من ملف الكود. لسه مفيش عندي إجابة مُراجَعة للبند ده.',
        sources: [{ page: String(best.page) }],
      };
    }
  } catch (e) {
    /* الفشل في تحميل البحث ما يمنعش الصفحة من الرد */
  }

  return {
    text: NOT_COVERED_TEXT,
    sources: [],
    note: files && files.length ? 'مرفق مع السؤال: ' + files.length + ' ملف' : undefined,
  };
}
