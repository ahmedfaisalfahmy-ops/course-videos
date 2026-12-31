const BUILD_TAG = (document.querySelector('meta[name="build"]') || {}).content || '';
let advisorP = null;
function advisor() {
  if (!advisorP) advisorP = import('./advisor.js?v=' + encodeURIComponent(BUILD_TAG));
  return advisorP;
}

const WELCOME = 'معاك م/ أحمد فيصل فهمي — مدرس مساعد كلية الهندسة، اتفضل اسأل';
const PHONE = '01095907227';

const SUGGESTS = [
  'إيه أقل غطاء خرساني مسموح للأعمدة؟',
  'امتى أشيل شدة السقف؟',
  'إزاي أستلم حديد الأساسات قبل الصب؟',
  'الخرسانة وصلت متأخرة — أعمل إيه؟',
  'إزاي أتأكد من منسوب الصفر قبل ما أبدأ؟',
  'إيه أقل مقاومة خرسانة للأعمدة؟',
];

const thread = document.getElementById('thread');
const suggests = document.getElementById('suggests');
const input = document.getElementById('input');
const sendBtn = document.getElementById('send');
const fileInput = document.getElementById('file');
const preview = document.getElementById('preview');
const newChatBtn = document.getElementById('newChat');
const newChatRow = document.getElementById('newChatRow');

let pendingFiles = [];
let busy = false;

/* ---------- shell: يتبع المساحة المرئية بدل 100dvh ----------
   لما الكيبورد يفتح، كروم بيسكرول الـlayout viewport عشان يقرّب الخانة،
   فالترويسة كانت تطلع بره الشاشة وما ترجعش. هنا بنثبّت #app على المساحة
   المرئية (visualViewport) وبنرجّع السكرول لصفر باستمرار. */
const appEl = document.getElementById('app');

function syncShell() {
  const vv = window.visualViewport;
  const h = vv && vv.height ? vv.height : window.innerHeight;
  const top = vv && typeof vv.offsetTop === 'number' ? vv.offsetTop : 0;
  if (appEl) {
    appEl.style.height = Math.round(h) + 'px';
    appEl.style.transform = 'translateY(' + Math.round(top) + 'px)';
  }
  window.scrollTo(0, 0);
  document.documentElement.scrollTop = 0;
  document.body.scrollTop = 0;
}

/* ---------- شريط تشخيص: بيظهر بس مع ?debug=1 ---------- */


function syncShellTwice() {
  syncShell();
  requestAnimationFrame(() => { syncShell(); });
}

if (window.visualViewport) {
  window.visualViewport.addEventListener('resize', syncShellTwice);
  window.visualViewport.addEventListener('scroll', syncShellTwice);
}
window.addEventListener('resize', syncShellTwice);
window.addEventListener('orientationchange', syncShellTwice);
window.addEventListener('scroll', syncShell);
window.addEventListener('load', syncShellTwice);
syncShell();

/* ---------- helpers ---------- */
function el(tag, cls, text) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text != null) n.textContent = text;
  return n;
}

function scrollDown() {
  requestAnimationFrame(() => { thread.scrollTop = thread.scrollHeight; });
}

function humanSize(b) {
  if (b < 1024) return b + ' B';
  if (b < 1024 * 1024) return Math.round(b / 1024) + ' KB';
  return (b / 1024 / 1024).toFixed(1) + ' MB';
}

/* ---------- messages ---------- */

// كل جزيرة لاتينية أو رياضية (حروف لاتينية أو يونانية مع شرطات أو شرطة سفلية أو أقواس
// أو رموز) تتلف في عزل ثنائي الاتجاه، عشان تفضل مقروءة من الشمال لليمين جوه نص عربي.
var LATRUN = /[A-Za-z0-9\u0370-\u03FF_\[\](){}.,:;+\-*\/=<>·×÷\u2212\u2248\u2264\u2265\u221a%°²³′″ \t]+/g;
function isoRun(s) {
  return String(s).replace(LATRUN, function (m) {
    if (!/[A-Za-z\u0370-\u03FF]/.test(m)) return m;
    var lead = m.match(/^\s*/)[0];
    var trail = m.match(/\s*$/)[0];
    var core = m.slice(lead.length, m.length - trail.length);
    var tail = '';
    var punct = core.match(/[.,:;]+$/);
    if (punct) { tail = punct[0]; core = core.slice(0, core.length - tail.length); }
    if (!core) return m;
    return lead + '\u2066' + core + '\u2069' + tail + trail;
  });
}

function isoNums(s) {
  return isoRun(s);
}

function addMessage({ role, text, files, tag, figures, sources }) {
  const row = el('div', 'ap-msg ' + (role === 'user' ? 'is-user' : 'is-bot'));
  const bubble = el('div', 'ap-bubble');
  bubble.textContent = isoRun(text);

  if (figures && figures.length) {
    figures.forEach((svg) => {
      const box = el('div', 'ap-figure');
      box.innerHTML = svg;
      bubble.appendChild(box);
    });
  }

  if (sources && sources.length) {
    const src = el('span', 'ap-tag');
    src.style.whiteSpace = 'pre-line';
    src.textContent = sources.map((x) => {
      const bits = [];
      if (x.clause) bits.push('بند ' + isoNums(x.clause));
      if (x.table) bits.push('جدول (' + isoNums(x.table) + ')');
      if (x.page) bits.push('صفحة ' + isoNums(x.page));
      return bits.join(' · ');
    }).join('\n');
    bubble.appendChild(src);
  }

  if (files && files.length) {
    const box = el('div', 'ap-files');
    files.forEach((f) => {
      if (f.url) {
        const img = document.createElement('img');
        img.src = f.url;
        img.alt = f.name || 'صورة';
        box.appendChild(img);
      } else {
        const chip = el('span', 'ap-file-chip');
        const nm = document.createElement('bdi');
        nm.textContent = (f.name || 'ملف') + ' · ' + humanSize(f.size || 0);
        chip.appendChild(nm);
        box.appendChild(chip);
      }
    });
    bubble.appendChild(box);
  }
  if (tag) {
    const t = el('span', 'ap-tag', tag);
    bubble.appendChild(t);
  }

  row.appendChild(bubble);
  thread.appendChild(row);
  scrollDown();
  return row;
}

function showTyping() {
  const row = el('div', 'ap-msg is-bot');
  row.id = 'typing';
  const b = el('div', 'ap-bubble ap-typing');
  b.setAttribute('aria-label', 'بيكتب…');
  b.appendChild(el('i'));
  b.appendChild(el('i'));
  b.appendChild(el('i'));
  row.appendChild(b);
  thread.appendChild(row);
  scrollDown();
  return row;
}

/* ---------- suggestions ---------- */
function renderSuggests() {
  suggests.innerHTML = '';
  SUGGESTS.forEach((q) => {
    const b = el('button', 'ap-chip', q);
    b.type = 'button';
    b.addEventListener('click', () => {
      input.value = q;
      autoGrow();
      submit();
    });
    suggests.appendChild(b);
  });
}

/* ---------- attachments ---------- */
function renderPreview() {
  preview.innerHTML = '';
  preview.hidden = pendingFiles.length === 0;
  pendingFiles.forEach((f, i) => {
    const chip = el('div', 'ap-pv');
    if (f.url) {
      const img = document.createElement('img');
      img.src = f.url;
      img.alt = f.name;
      chip.appendChild(img);
    }
    const nm = el('span', 'ap-pv-name');
    const bdi = document.createElement('bdi');
    bdi.textContent = f.name;
    nm.appendChild(bdi);
    nm.appendChild(document.createTextNode(' · ' + humanSize(f.size)));
    chip.appendChild(nm);
    const x = el('button', null, '×');
    x.type = 'button';
    x.setAttribute('aria-label', 'شيل ' + f.name);
    x.addEventListener('click', () => {
      pendingFiles.splice(i, 1);
      renderPreview();
    });
    chip.appendChild(x);
    preview.appendChild(chip);
  });
}

fileInput.addEventListener('change', () => {
  Array.from(fileInput.files || []).forEach((f) => {
    pendingFiles.push({
      name: f.name,
      size: f.size,
      type: f.type,
      file: f,
      url: f.type.startsWith('image/') ? URL.createObjectURL(f) : null,
    });
  });
  fileInput.value = '';
  renderPreview();
});

/* ---------- composer ---------- */
function autoGrow() {
  // ارتفاع خانة الكتابة ثابت (52px) زي شات التطبيق — مفيش تمدّد.
  input.scrollTop = 0;
}
input.addEventListener('input', autoGrow);
input.addEventListener('focus', () => {
  syncShellTwice();
  setTimeout(() => { syncShellTwice(); scrollDown(); }, 300);
});

/* مفيش pinch-zoom على الصفحة */
document.addEventListener('gesturestart', (e) => e.preventDefault());
document.addEventListener('gesturechange', (e) => e.preventDefault());
document.addEventListener('gestureend', (e) => e.preventDefault());
input.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    submit();
  }
});
sendBtn.addEventListener('click', submit);

async function submit() {
  const question = input.value.trim();
  if (!question || busy) return;

  busy = true;
  sendBtn.disabled = true;

  const files = pendingFiles.slice();
  if (newChatRow) newChatRow.hidden = false;
  addMessage({ role: 'user', text: question, files });
  input.value = '';
  autoGrow();
  pendingFiles = [];
  renderPreview();
  suggests.innerHTML = '';

  const typing = showTyping();
  let reply;
  try {
    reply = await (await advisor()).askAdvisor({ question, files });
  } catch (err) {
    reply = { text: 'حصل خطأ في الاتصال بالمحرك. جرّب تاني.' };
  }
  typing.remove();
  addMessage({
    role: 'bot',
    text: reply.text,
    tag: reply.note,
    figures: reply.figures,
    sources: reply.sources,
  });

  busy = false;
  sendBtn.disabled = false;
  input.focus();
}

/* ---------- new chat ---------- */
newChatBtn.addEventListener('click', () => {
  pendingFiles = [];
  renderPreview();
  start();
  input.value = '';
  autoGrow();
  input.focus();
});

/* ---------- start ---------- */
function start() {
  thread.innerHTML = '';
  if (newChatRow) { newChatRow.hidden = true; thread.appendChild(newChatRow); }
  addMessage({ role: 'bot', text: WELCOME, tag: PHONE });
  thread.appendChild(suggests);
  renderSuggests();
}

start();
