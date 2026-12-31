import { askAdvisor } from './advisor.js';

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
  updateDiag();
}

/* ---------- شريط تشخيص: بيظهر بس مع ?debug=1 ---------- */
const diagEl = document.getElementById('diag');
const DEBUG = new URLSearchParams(location.search).get('debug') === '1';

function updateDiag() {
  if (!DEBUG || !diagEl) return;
  const vv = window.visualViewport;
  const vw = vv && vv.width ? vv.width : window.innerWidth;
  const de = document.documentElement;
  const bd = document.body;
  const off = [];
  const all = document.querySelectorAll('body *');
  for (let i = 0; i < all.length && off.length < 3; i++) {
    const e = all[i];
    if (e === diagEl) continue;
    const r = e.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) continue;
    if (r.left < -0.5 || r.right > vw + 0.5) {
      const name = (e.className || e.tagName).toString().split(' ')[0].slice(0, 18);
      off.push(name + ' ' + Math.round(r.left) + '/' + Math.round(r.right));
    }
  }
  diagEl.textContent = [
    'win ' + innerWidth + 'x' + innerHeight + ' dpr' + devicePixelRatio + ' scr' + screen.width + 'x' + screen.height,
    'vv ' + (vv ? Math.round(vv.width) + 'x' + Math.round(vv.height) + ' s' + vv.scale.toFixed(2) + ' o' + Math.round(vv.offsetLeft) + ',' + Math.round(vv.offsetTop) : 'n/a'),
    'de ' + de.clientWidth + '/' + de.scrollWidth + ' ch' + de.clientHeight + '/' + de.scrollHeight + ' bd ' + bd.clientWidth + '/' + bd.scrollWidth,
    'off: ' + (off.length ? off.join(' | ') : 'none') + ' | ' + ((navigator.userAgent.match(/Chrome\/[\d.]+/) || ['ua?'])[0].replace('Chrome/', 'c'))
  ].join('\n');
  diagEl.hidden = false;
}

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
function addMessage({ role, text, files, tag }) {
  const row = el('div', 'ap-msg ' + (role === 'user' ? 'is-user' : 'is-bot'));
  const bubble = el('div', 'ap-bubble');
  bubble.textContent = text;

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
    reply = await askAdvisor({ question, files });
  } catch (err) {
    reply = { text: 'حصل خطأ في الاتصال بالمحرك. جرّب تاني.' };
  }
  typing.remove();
  addMessage({
    role: 'bot',
    text: reply.text,
    tag: reply.note,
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
