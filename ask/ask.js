import { askAdvisor } from './advisor.js';

const WELCOME = 'معاك م/ أحمد فيصل فهمي — مدرس مساعد كلية الهندسة، اتفضل اسأل';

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

let pendingFiles = [];
let busy = false;

/* ---------- helpers ---------- */
function el(tag, cls, text) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text != null) n.textContent = text;
  return n;
}

function scrollDown() {
  requestAnimationFrame(() => {
    thread.scrollTop = thread.scrollHeight;
    requestAnimationFrame(() => { thread.scrollTop = thread.scrollHeight; });
  });
}

/* ---------- viewport / keyboard ---------- */
const vv = window.visualViewport;
function setAppHeight() {
  const h = vv && vv.height ? vv.height : window.innerHeight;
  if (h > 0) document.documentElement.style.setProperty('--app-h', Math.round(h) + 'px');
}
let vvTimer;
function onViewportChange() {
  clearTimeout(vvTimer);
  vvTimer = setTimeout(() => { setAppHeight(); scrollDown(); }, 60);
}
setAppHeight();
if (vv) { vv.addEventListener('resize', onViewportChange); vv.addEventListener('scroll', onViewportChange); }
window.addEventListener('resize', onViewportChange);
window.addEventListener('orientationchange', onViewportChange);
window.addEventListener('load', () => { setAppHeight(); scrollDown(); });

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
  input.style.height = 'auto';
  input.style.height = Math.min(input.scrollHeight, 120) + 'px';
}
input.addEventListener('input', autoGrow);
input.addEventListener('focus', () => setTimeout(() => { setAppHeight(); scrollDown(); }, 300));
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
  thread.innerHTML = '';
  pendingFiles = [];
  renderPreview();
  start();
  input.value = '';
  autoGrow();
  input.focus();
});

/* ---------- start ---------- */
function start() {
  addMessage({ role: 'bot', text: WELCOME });
  thread.appendChild(suggests);
  renderSuggests();
}

start();
