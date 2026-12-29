# -*- coding: utf-8 -*-
"""Lesson 17 (topic 15) drawings: base rebar section, installation order, common errors."""
import os

ROOT = os.environ.get('COURSE_ROOT') or os.path.dirname(os.path.abspath(__file__))
DRAW = [os.path.join(ROOT, 'public', 'drawings')]
for base in DRAW:
    os.makedirs(base, exist_ok=True)

BLUE = '#0D1526'
COPPER = '#C08A4E'
COPPER_INK = '#9A6631'
GREEN = '#2F6B4F'
RED = '#A33A2A'
FONT = "Noto Naskh Arabic, Noto Sans Arabic, sans-serif"
AR = '١٢٣٤٥٦٧٨٩'


def write(name, body, w=600, h=380, extra_defs=''):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">
<defs>
<pattern id="conc" width="8" height="8" patternUnits="userSpaceOnUse"><path d="M0 8 L8 0" stroke="{BLUE}" stroke-width="0.8" opacity="0.3"/></pattern>
<pattern id="soil" width="10" height="10" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1" fill="{COPPER_INK}" opacity="0.4"/><circle cx="8" cy="7" r="1" fill="{COPPER_INK}" opacity="0.4"/></pattern>
<marker id="a1" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="{BLUE}"/></marker>
<marker id="a2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="{COPPER_INK}"/></marker>
<marker id="a3" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="{RED}"/></marker>
{extra_defs}
</defs>
<rect width="100%" height="100%" fill="#ffffff"/>
<style>
text {{ font-family: {FONT}; fill: #0D1526; font-size: 16px; text-anchor: middle; direction: rtl; }}
.ttl {{ font-size: 19px; font-weight: 700; fill: {BLUE}; }}
.lbl {{ font-size: 14px; fill: #3C4658; }}
.sm {{ font-size: 12.5px; fill: #3C4658; }}
.bold {{ font-weight: 700; }}
.white {{ fill: #FFFFFF; font-weight: 700; }}
.rt {{ text-anchor: end; direction: ltr; }}
</style>
{body}
</svg>
'''
    for base in DRAW:
        with open(os.path.join(base, name), 'w', encoding='utf-8') as fh:
            fh.write(svg)
    print('wrote', name, len(svg))


# ---------- 1. section through a base ----------
def section():
    o = ['<text x="300" y="26" class="ttl">قطاع في قاعدة مسلحة</text>']
    # soil + blinding
    o.append(f'<rect x="70" y="278" width="460" height="26" fill="url(#soil)" opacity="0.55"/>')
    o.append('<text x="300" y="296" class="sm" style="font-size:12px;fill:#6B5B4A">تربة</text>')
    o.append(f'<rect x="70" y="252" width="460" height="26" fill="url(#conc)" stroke="{BLUE}" stroke-width="1.1"/>')
    o.append('<text x="300" y="270" class="sm" style="font-size:12.5px">خرسانة النظافة</text>')
    # base body
    o.append(f'<rect x="150" y="110" width="300" height="142" fill="#FFFFFF" stroke="{BLUE}" stroke-width="1.8"/>')
    # bottom mesh
    for dy in (228, 238):
        o.append(f'<line x1="162" y1="{dy}" x2="438" y2="{dy}" stroke="{COPPER_INK}" stroke-width="2.4"/>')
    # top mesh + chairs
    for dy in (130, 140):
        o.append(f'<line x1="162" y1="{dy}" x2="438" y2="{dy}" stroke="{COPPER_INK}" stroke-width="2.4"/>')
    for cx in (195, 300, 405):
        o.append(f'<line x1="{cx}" y1="140" x2="{cx}" y2="228" stroke="{COPPER}" stroke-width="2.4"/>')
    # dowels
    for dx in (250, 350):
        o.append(f'<line x1="{dx}" y1="130" x2="{dx}" y2="62" stroke="{RED}" stroke-width="3.2"/>')
    o.append(f'<line x1="466" y1="76" x2="354" y2="76" stroke="{RED}" stroke-width="1.2" marker-end="url(#a1)"/>')
    o.append('<text x="472" y="72" class="rt bold" style="font-size:13px;fill:#A33A2A">أشاير الأعمدة</text>')
    # top steel
    o.append(f'<line x1="542" y1="135" x2="452" y2="135" stroke="{BLUE}" stroke-width="1.2" marker-end="url(#a1)"/>')
    o.append('<text x="548" y="131" class="rt sm" style="font-size:12.5px">حديد علوي</text>')
    # bottom steel
    o.append(f'<line x1="542" y1="233" x2="452" y2="233" stroke="{BLUE}" stroke-width="1.2" marker-end="url(#a1)"/>')
    o.append('<text x="548" y="229" class="rt sm" style="font-size:12.5px">الفرشة السفلية</text>')
    # side cover (between the outer steel and the side face)
    o.append(f'<line x1="112" y1="196" x2="158" y2="196" stroke="{GREEN}" stroke-width="1.2" marker-end="url(#a1)"/>')
    o.append('<text x="106" y="192" class="rt sm" style="font-size:12.5px">غطاء جانبي</text>')
    # bottom cover (between the bottom mesh and the bottom face) - inside the body
    o.append('<text x="247" y="214" class="sm" style="font-size:12.5px;fill:#2E6B3E">غطاء سفلي</text>')
    o.append(f'<line x1="247" y1="218" x2="247" y2="245" stroke="{GREEN}" stroke-width="1.2" marker-end="url(#a1)"/>')
    o.append('<text x="300" y="326" class="lbl">الغطاء مطلوب تحت حديد الفرشة، وعلى جوانب القاعدة، وفوق الحديد العلوي.</text>')
    return chr(10).join(o)


# ---------- 2. installation order ----------
def sequence():
    items = [
        ('فرش الحديد السفلي', 'في الاتجاه الصحيح وبتوزيع متساوي'),
        ('الحديد العلوي على الكراسي', 'بالمنسوب المطلوب'),
        ('تسليح الأعمدة (الأشاير)', 'وربطه بشبكة القاعدة'),
        ('الكانات والحواف', 'حسب الرسومات'),
        ('الأغطية', 'من أسفل ومن الجوانب ومن أعلى'),
    ]
    o = ['<text x="300" y="26" class="ttl">تسلسل تركيب التسليح</text>']
    y = 46
    for i, (title, sub) in enumerate(items, 1):
        o.append(f'<rect x="110" y="{y}" width="380" height="50" rx="6" fill="#F8F4EE" stroke="{COPPER}" stroke-width="1.2"/>')
        o.append(f'<circle cx="466" cy="{y+25}" r="13" fill="{BLUE}"/>')
        o.append(f'<text x="466" y="{y+30}" class="white" style="font-size:13px">{AR[i-1]}</text>')
        o.append(f'<text x="290" y="{y+21}" class="bold" style="font-size:14.5px">{title}</text>')
        o.append(f'<text x="290" y="{y+39}" class="sm">{sub}</text>')
        if i < len(items):
            o.append(f'<line x1="300" y1="{y+50}" x2="300" y2="{y+56}" stroke="{COPPER_INK}" stroke-width="1.5" marker-end="url(#a2)"/>')
        y += 56
    o.append('<text x="300" y="352" class="lbl">الغطاء بيتظبط في الآخر قبل الصب، مش بعد ما الخرسانة تنشف.</text>')
    return '\n'.join(o)


# ---------- 3. common errors ----------
def errors():
    items = [
        ('قلب اتجاه الفرشة', 'الرئيسي بقى في الاتجاه الغلط'),
        ('كراسي غير كافية', 'الحديد العلوي بيهبط أثناء الصب'),
        ('أشاير بموضع غلط', 'تقسيط مخالف للمحاور'),
        ('أغطية غير كافية', 'صدأ مبكر في القاعدة'),
    ]
    o = ['<text x="300" y="26" class="ttl">أخطاء متكررة في تسليح القاعدة</text>']
    y = 58
    for title, sub in items:
        o.append(f'<rect x="70" y="{y}" width="460" height="58" rx="6" fill="#FFFFFF" stroke="{COPPER}" stroke-width="1.1"/>')
        o.append(f'<circle cx="510" cy="{y+29}" r="6" fill="{RED}"/>')
        o.append(f'<text x="494" y="{y+26}" class="rt bold" style="font-size:14px">{title}</text>')
        o.append(f'<text x="494" y="{y+45}" class="rt sm" style="font-size:12.5px">{sub}</text>')
        y += 66
    o.append('<text x="300" y="348" class="lbl">الأربع أخطاء دول بيضعّفوا القاعدة من غير ما تبان في الصب.</text>')
    return '\n'.join(o)


write('15-base-rebar-section.svg', section(), h=332)
write('15-rebar-sequence.svg', sequence())
write('15-rebar-errors.svg', errors())
