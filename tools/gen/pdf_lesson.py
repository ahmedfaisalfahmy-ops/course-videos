#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build an A4 Arabic (RTL) PDF for one lesson from the same JSON the page reads.

Usage:  python3 pdf_lesson.py 13 [14 15 ...]      (no args = all lessons)
Output: /downloads/course-tracker/public/lessons/<n>.pdf

Design: cover page, navy (#0D1526) + copper (#C08A4E) identity, coloured section bars,
boxed code clauses with literal text and an execution-requirement box, zebra terms table,
numbered worked-example steps, and a stamped page number on every page.
"""
import html
import json
import os
import re
import subprocess
import sys
import tempfile

# Content root: the course project (src/content, src/data, public/lessons,
# public/drawings). Defaults to this folder, which carries a runnable example
# for lesson 15; point COURSE_ROOT at the real project to build any lesson.
ROOT = os.environ.get('COURSE_ROOT') or os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(ROOT, 'src', 'content')
CHAPTERS = os.path.join(ROOT, 'src', 'data', 'chapters.json')
VIDEOS = os.path.join(ROOT, 'src', 'data', 'videos.json')
PLAN = os.path.join(ROOT, 'src', 'data', 'plan.json')


def seq_map():
    """Running-order number per topic id (1..N over the chapters). The id, the URL and
    the PDF file name never change; only the number the reader sees."""
    try:
        with open(CHAPTERS, encoding='utf-8') as f:
            chapters = json.load(f)
    except OSError:
        return {}
    out, seq = {}, 0
    for chapter in chapters:
        for tid in chapter.get('topics', []):
            seq += 1
            out[tid] = seq
    return out


def plan_ref_map():
    """Plan lesson numbers that teach each topic, as a ready-to-print string."""
    try:
        with open(PLAN, encoding='utf-8') as f:
            days = json.load(f).get('days', [])
    except OSError:
        return {}
    by_topic = {}
    for day in days:
        for tid in day.get('topics', []) or []:
            by_topic.setdefault(tid, []).append(day['n'])
    out = {}
    for tid, nums in by_topic.items():
        nums = sorted(nums)
        contiguous = len(nums) > 1 and nums[-1] - nums[0] == len(nums) - 1
        out[tid] = '%s–%s' % (ar(nums[0]), ar(nums[-1])) if contiguous else '، '.join(ar(x) for x in nums)
    return out
OUTDIR = os.path.join(ROOT, 'public', 'lessons')
AUTHOR = 'م/ أحمد فيصل فهمي'
OFFICE = 'Ahmed Faisal Design & Build'
PHONE = '01095907227'
COURSE = 'منصة تنفيذ المنشآت الخرسانية'
FILE_URL = 'https://ahmedfaisalfahmy-ops.github.io/course-videos'

NAVY = '#0D1526'
COPPER = '#C08A4E'
COPPER_INK = '#9A6631'

AR_DIGITS = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
          'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']

LATIN_RUN = re.compile(r'(\([^)]*[A-Za-z][^)]*\)|[A-Za-z][A-Za-z0-9.\-/ ]*)')


def ar(value):
    return str(value).translate(AR_DIGITS)


def esc(text):
    return html.escape(str(text), quote=False)


NUM_RUN = re.compile(r'([٠-٩0-9]+(?:\s*[-–:/×=]\s*[٠-٩0-9٫]+)+)')


def rich(text):
    """Same rule as the page: Latin runs in <bdi>, and digit runs joined by - / : × = kept LTR."""
    text = esc(text)
    out = []
    for i, part in enumerate(LATIN_RUN.split(text)):
        if i % 2 == 1:
            out.append('<bdi>%s</bdi>' % part)
        else:
            sub = []
            for j, q in enumerate(NUM_RUN.split(part)):
                sub.append('<span style="direction:ltr;unicode-bidi:bidi-override">%s</span>' % q if j % 2 == 1 else q)
            out.append(''.join(sub))
    return ''.join(out)


def short_title(t):
    """The running head repeats on every page, so it carries the plain title:
    a parenthetical gloss belongs to the title once, not on 19 pages."""
    return re.sub(r'\s*\([^)]*\)\s*$', '', t or '').strip()


def block_html(block):
    tone = block.get('tone')
    result = block.get('result')
    parts = []
    if block.get('h'):
        parts.append('<h3>%s</h3>' % rich(block['h']))
    if block.get('p'):
        parts.append('<p>%s</p>' % rich(block['p']))
    if 'ul' in block:
        steps = block.get('h', '').startswith('مثال')
        items = ''.join('<li>%s</li>' % rich(x) for x in block['ul'])
        parts.append(('<ol class="steps">%s</ol>' if steps else '<ul>%s</ul>') % items)
    if block.get('table'):
        t = block['table']
        th = ''.join('<th>%s</th>' % rich(c) for c in t['head'])
        rows = ''.join('<tr>%s</tr>' % ''.join('<td>%s</td>' % rich(c) for c in r)
                       for r in t['rows'])
        parts.append('<table class="grid"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>' % (th, rows))
    if result:
        parts.append('<p class="result">%s</p>' % rich(result))
    body = ''.join(parts)
    keep = ' keep' if (block.get('ul') and not block.get('table') and len(block['ul']) <= 6) else ''
    if tone == 'warn':
        return '<div class="warn">%s</div>' % body
    return '<div class="blk%s">%s</div>' % (keep, body)


def cover_html(topic, chapter_title):
    n = topic.get('shown_n') or topic['n']
    sub = []
    if topic.get('tagline'):
        sub.append(rich(topic['tagline']))
    if topic.get('ch'):
        sub.append('الفصل %s — %s' % (ar(topic['ch']), rich(chapter_title)))
    if topic.get('plan_ref'):
        sub.append('رقم الدرس في الخطة: %s' % topic['plan_ref'])
    return ('<section class="cover">'
            '<div class="cover-top">'
            '<div class="cover-band"></div>'
            '<div class="cover-platform">%s</div>'
            '<div class="cover-author">%s</div>'
            '</div>'
            '<div class="cover-mid">'
            '<div class="cover-num">درس %s</div>'
            '<h1 class="cover-title">%s</h1>'
            '<div class="cover-sub">%s</div>'
            '</div>'
            '<div class="cover-foot">'
            '<div class="cover-office"><span class="latin">%s</span><span class="phone">%s</span></div>'
            '</div>'
            '</section>'
            % (esc(COURSE), esc(AUTHOR), ar(n), rich(topic['title']), ' · '.join(sub),
               esc(OFFICE), esc(PHONE)))


def figure_html(d):
    src = d['src']
    if not (src.startswith('http') or src.startswith('file:')):
        src = 'file://' + os.path.join(ROOT, 'public', src)
    cap = d.get('caption', '')
    return '<figure><img src="%s" alt="%s"/><figcaption>%s</figcaption></figure>' % (
        esc(src), esc(cap), rich(cap))


def keycard_html(topic):
    facts = topic.get('keyFacts') or []
    if not facts:
        return ''
    items = ''.join('<div class="kc-item"><span class="kc-k">%s</span><span class="kc-v">%s</span></div>'
                    % (rich(f['k']), rich(f['v'])) for f in facts)
    return ('<div class="keycard"><div class="kc-head">%s</div><div class="kc-grid">%s</div></div>'
            % (rich(topic.get('keyTitle') or 'خلاصة الدرس في أرقام'), items))


def lesson_html(topic, chapter_title, chapters_count, videos=None):
    n = topic.get('shown_n') or topic['n']
    # the printed URL must be the real route: the FILE id, ASCII digits
    file_n = topic.get('file_n') or topic['n']
    ch = topic.get('ch')

    drawings = topic.get('drawings', [])
    parts = []
    head = ('<div class="doc-head">'
            '<div class="who"><strong>%s</strong><span class="phone">%s</span></div>'
            '<div class="what">درس رقم %s — %s</div>'
            '</div>' % (esc(AUTHOR), esc(PHONE), ar(n), rich(short_title(topic['title']))))

    parts.append('<h1 class="lesson-title">%s</h1>' % rich(topic['title']))
    sub = []
    if topic.get('tagline'):
        sub.append(rich(topic['tagline']))
    if ch:
        sub.append('الفصل %s — %s' % (ar(ch), rich(chapter_title)))
    parts.append('<p class="tagline">%s</p>' % ' · '.join(sub))
    if topic.get('plan_ref'):
        parts.append('<p class="planref">رقم الدرس في الخطة: %s</p>' % topic['plan_ref'])
    parts.append(keycard_html(topic))

    sum_parts = []
    for b in topic.get('summary', []):
        sum_parts.append(block_html(b))
        for d in drawings:
            anchor = d.get('after_h')
            if anchor and b.get('h') and b['h'].startswith(anchor):
                sum_parts.append(figure_html(d))
    parts.append('<section><h2>الشرح</h2>%s</section>' % ''.join(sum_parts))

    terms = topic.get('terms', [])
    closing = topic.get('closing') or []
    if terms:
        rows = ''.join('<tr><td class="en"><bdi>%s</bdi></td><td>%s</td><td>%s</td></tr>'
                       % (esc(t['en']), rich(t['ar']), rich(t['def'])) for t in terms)
        parts.append('<section class="terms-sec"><h2>مصطلحات الدرس</h2>'
                     '<table class="grid terms"><thead><tr><th>English</th><th>العربي</th><th>المعنى في سطر</th></tr></thead>'
                     '<tbody>%s</tbody></table></section>' % rows)
    review = topic.get('review') or []
    if review:
        qs = ''.join('<li>%s</li>' % rich(q) for q in review)
        parts.append('<section class="review"><h2>%s</h2>'
                     '<p class="rhint">الإجابات كلها في الشرح فوق.</p>'
                     '<ol class="rev">%s</ol></section>'
                     % (rich(topic.get('reviewTitle') or 'أسئلة مراجعة سريعة'), qs))
    if closing:
        body = ''.join(block_html(b) for b in closing)
        parts.append('<section class="closing"><h2>%s</h2>%s</section>'
                     % (rich(topic.get('closingTitle') or 'خلاصة الدرس'), body))

    clauses = topic.get('clauses', [])
    if clauses:
        items = []
        for c in clauses:
            tags = []
            tbl = ''
            if c.get('table'):
                tags.append('<span class="tag">جدول</span>')
                t = c['table']
                th = ''.join('<th>%s</th>' % rich(x) for x in t['head'])
                trs = ''.join('<tr>%s</tr>' % ''.join('<td>%s</td>' % rich(cell) for cell in row)
                              for row in t['rows'])
                tbl = '<table class="grid"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>' % (th, trs)
            if c.get('page'):
                tags.append('<span class="tag tag-page">صفحة %s</span>' % rich(c['page']))
            req = ('<p class="req"><b>المطلوب تنفيذيًا:</b> %s</p>' % rich(c['req'])) if c.get('req') else ''
            items.append('<article class="clause"><div class="clause-head"><span class="ref">%s</span>%s</div>'
                         '<p class="quote">%s</p>%s%s</article>'
                         % (rich(c['ref']), ''.join(tags), rich(c['text']), tbl, req))
        parts.append('<section><h2>بنود الكود</h2>%s</section>' % ''.join(items))

    leftovers = [d for d in drawings if not d.get('after_h')]
    if leftovers:
        figs = ''.join(figure_html(d) for d in leftovers)
        parts.append('<section><h2>رسومات توضيحية</h2>%s</section>' % figs)

    sources = topic.get('sources', [])
    if sources:
        items = ''.join('<li><span class="src-label">%s</span>%s</li>'
                        % (rich(s['label']), ('<span class="src-note">%s</span>' % rich(s['note'])) if s.get('note') else '')
                        for s in sources)
        parts.append('<section><h2>المصادر</h2><ul class="sources">%s</ul></section>' % items)

    if videos:
        items = []
        for i, v in enumerate(videos):
            title = v.get('title') or 'فيديو %s' % ar(i + 1)
            dur = ('<span class="v-dur">%s</span>' % esc(v['duration'])) if v.get('duration') else ''
            if v.get('pending'):
                items.append('<li><span class="v-title">%s</span>%s<span class="v-url">%s</span></li>'
                             % (rich(title), dur, esc(v.get('note') or 'بيتجهز')))
                continue
            url = (v.get('alt') or v.get('url') or '').replace('/preview', '/view')
            if not url.startswith('http'):
                url = ''
            summ = ('<span class="v-sum">%s</span>' % rich(v['summary'])) if v.get('summary') else ''
            items.append('<li><span class="v-title">%s</span>%s%s%s</li>'
                         % (rich(title), dur, summ, ('<span class="v-url"><bdi>%s</bdi></span>' % esc(url)) if url else ''))
        parts.append('<section><h2>الفيديو</h2><ul class="videos">%s</ul>'
                     '<p class="note">الفيديوهات مدمجة في صفحة الدرس على المنصة وبتتفرج عليها من هناك.</p></section>'
                     % ''.join(items))
    # no video for this lesson: the section is omitted entirely, never a placeholder
    # the printed URL must match the real route (/t/6), so it stays ASCII
    parts.append('<p class="link">صفحة الدرس: <bdi>%s/t/%s</bdi></p>' % (esc(FILE_URL), str(file_n)))

    foot = ('<div class="doc-foot">'
            '<span class="foot-name">%s — %s</span>'
            '<span class="foot-mid">%s · درس %s</span>'
            '</div>' % (esc(AUTHOR), esc(PHONE), esc(COURSE), ar(n)))

    body = '\n'.join(parts)
    content = ('<table class="doc"><thead><tr><td>' + head + '</td></tr></thead>'
               '<tfoot><tr><td>' + foot + '</td></tr></tfoot>'
               '<tbody><tr><td>' + body + '</td></tr></tbody></table>')
    title = 'درس %s — %s | %s' % (ar(n), topic['title'], AUTHOR)
    doc = PAGE.replace('{{TITLE}}', esc(title))
    doc = doc.replace('{{COVER}}', cover_html(topic, chapter_title))
    doc = doc.replace('{{BODY}}', content)
    return doc


PAGE = """<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8"><title>{{TITLE}}</title>
<style>
@page { size: A4; margin: 11mm 13mm 10mm 13mm; }
html, body { margin: 0; padding: 0; }
body {
  font-family: 'Noto Naskh Arabic', 'Noto Sans Arabic', 'Segoe UI', serif;
  font-size: 11.5pt; line-height: 1.8; color: #0D1526;
  -webkit-print-color-adjust: exact; print-color-adjust: exact;
}

/* ---------- cover ---------- */
.cover { page-break-after: always; height: 268mm; position: relative; padding: 0; }
.cover-top { }
.cover-band { height: 7mm; background: #0D1526; border-bottom: 1.4mm solid #C08A4E; }
.cover-kicker { margin-top: 6mm; font-size: 12pt; color: #C08A4E; font-weight: bold; letter-spacing: 0; }
.cover-platform { margin-top: 9mm; font-size: 16.5pt; line-height: 1.4; color: #0D1526; font-weight: bold; }
.cover-author { margin-top: 2.5mm; font-size: 12.5pt; color: #9A6631; font-weight: bold; }
.cover-mid { margin-top: 58mm; }
.cover-num {
  display: inline-block; font-size: 11pt; font-weight: bold; color: #fff; background: #C08A4E;
  padding: 1.4mm 5mm; border-radius: 1.5mm; margin-bottom: 6mm;
}
.cover-title { font-size: 34pt; line-height: 1.25; margin: 0 0 5mm 0; color: #0D1526; font-weight: bold; }
.cover-sub { font-size: 12.5pt; color: #6B6157; }
.cover-foot {
  position: absolute; bottom: 0; left: 0; right: 0;
  border-top: 0.8pt solid #E6DACB; padding-top: 4mm;
  display: flex; justify-content: space-between; align-items: flex-end;
}
.cover-office strong { display: block; font-size: 13pt; color: #0D1526; }
.cover-office .latin { display: block; font-family: 'Noto Sans', 'DejaVu Sans', sans-serif; font-size: 9.5pt; color: #9A6631; direction: ltr; text-align: right; }
.cover-office .phone { display: block; font-size: 11pt; color: #0D1526; letter-spacing: .6px; }
.cover-date { font-size: 10pt; color: #6B6157; }

/* ---------- running head / foot ---------- */
table.doc { width: 100%; border-collapse: collapse; }
table.doc > thead > tr > td, table.doc > tfoot > tr > td { padding: 0; }
.doc-head {
  display: flex; justify-content: space-between; align-items: baseline;
  border-bottom: 0.8pt solid #C08A4E; padding: 0 0 2.5mm 0; margin: 0 0 6mm 0;
}
.doc-head .who { font-size: 11pt; }
.doc-head .who strong { color: #0D1526; }
.doc-head .phone { margin-inline-start: 6px; color: #9A6631; letter-spacing: .5px; }
.doc-head .what { font-size: 9.5pt; color: #6B6157; text-align: left; max-width: 45%; }
.doc-foot {
  display: flex; justify-content: space-between; align-items: baseline; gap: 4mm;
  border-top: 0.8pt solid #E6DACB; padding: 2.5mm 0 0 0; margin: 6mm 0 0 0;
  font-size: 8.5pt; color: #6B6157;
}
.doc-foot .foot-mid { color: #9A6631; }

/* ---------- type ---------- */
h1.lesson-title { font-size: 22pt; margin: 0 0 2mm 0; color: #0D1526; line-height: 1.35; }
.tagline { margin: 0 0 2mm 0; color: #9A6631; font-size: 10.5pt; }
.planref { margin: 0 0 6mm 0; color: #6b7280; font-size: 9pt; }
h2 {
  font-size: 13pt; color: #FFFFFF; margin: 9mm 0 4mm 0;
  padding: 2mm 4mm 2mm 3mm; border-radius: 1.5mm;
  background: #0D1526; border-inline-start: 4.5pt solid #C08A4E;
  break-after: avoid;
}
.keycard { border: 0.8pt solid #E2D8CB; border-radius: 2.5mm; margin: 0 0 5.5mm 0; break-inside: avoid; }
.keycard .kc-head {
  background: #0D1526; color: #FFFFFF; font-weight: bold; font-size: 11pt;
  padding: 2mm 3.5mm; border-bottom: 1.3mm solid #C08A4E; border-radius: 2.2mm 2.2mm 0 0;
}
.keycard .kc-grid { display: grid; grid-template-columns: 1fr 1fr; }
.keycard .kc-item { padding: 2.2mm 3.5mm; border-top: 0.5pt solid #EFE4D6; }
.keycard .kc-item:nth-child(odd) { border-inline-end: 0.5pt solid #EFE4D6; }
.keycard .kc-k { display: block; font-size: 8.8pt; color: #9A6631; font-weight: bold; }
.keycard .kc-v { display: block; font-size: 10.3pt; color: #0D1526; }
h3 { font-size: 11.5pt; color: #9A6631; margin: 3.4mm 0 1.4mm 0; break-after: avoid; }
p { margin: 0 0 2.2mm 0; orphans: 2; widows: 2; }
ul { margin: 0 0 2.4mm 0; padding-inline-start: 6mm; }
li { margin: 0 0 1.1mm 0; break-inside: avoid; }
li::marker { color: #C08A4E; }
ol.steps { margin: 0 0 3mm 0; padding-inline-start: 7mm; list-style-type: arabic-indic; }
ol.steps li { margin: 0 0 1.8mm 0; }
ol.steps li::marker { color: #C08A4E; font-weight: bold; }
.note { color: #7A736A; font-size: 10pt; font-style: italic; }

/* ---------- tables ---------- */
table.grid { width: 100%; border-collapse: collapse; margin: 1.6mm 0 3.2mm 0; font-size: 10pt; }
table.grid th, table.grid td { border: 0.5pt solid #E2D8CB; padding: 2mm 2.5mm; text-align: right; vertical-align: top; }
table.grid th { background: #0D1526; color: #FFFFFF; font-weight: bold; border-color: #0D1526; }
table.grid tbody tr:nth-child(even) td { background: #F8F4EE; }
table.terms td.en { direction: ltr; text-align: left; font-family: 'Noto Sans', 'DejaVu Sans', sans-serif; color: #0D1526; }

/* ---------- warnings & results ---------- */
.warn {
  background: #FCEFEA; border: 0.8pt solid #E4B4A4; border-inline-start: 3.4pt solid #B03A2E;
  border-radius: 2mm; padding: 3mm 3.5mm; margin: 0 0 4mm 0;
}
.warn h3 { margin-top: 0; color: #9B2C1C; }
.warn li::marker { color: #B03A2E; }
.result {
  background: #FAF4EC; border: 0.7pt solid #E6D3BC; border-radius: 2mm;
  padding: 2mm 3mm; color: #9A6631; font-weight: bold; font-size: 11pt;
}

/* ---------- code clauses ---------- */
.clause {
  background: #FBF8F3; border: 0.7pt solid #EADFD0; border-radius: 2.5mm;
  padding: 2.4mm 3mm; margin: 0 0 3mm 0; font-size: 10.5pt; line-height: 1.65;
}
.clause-head { margin-bottom: 2mm; display: flex; align-items: center; gap: 2mm; flex-wrap: wrap; }
.clause-head .ref {
  font-weight: bold; color: #FFFFFF; background: #C08A4E;
  padding: 0.7mm 3mm; border-radius: 1.2mm; font-size: 10pt;
}
.clause-head .tag {
  font-size: 8.8pt; color: #FFFFFF; background: #0D1526;
  padding: 0.6mm 2.4mm; border-radius: 1.2mm;
}
.clause-head .tag-page { background: #4A5568; }
.clause .quote {
  margin: 0; background: #FFFFFF; border: 0.6pt solid #E3D9CB;
  border-radius: 1.5mm; padding: 2mm 2.6mm;
}
.clause table.grid { margin: 1.6mm 0 2mm 0; font-size: 9.6pt; }
.clause table.grid th, .clause table.grid td { padding: 1.5mm 2.2mm; }
.clause .req {
  margin: 1.6mm 0 0; padding: 1.6mm 2.6mm; background: #EAF3EA; border: 0.6pt solid #CBE0CB;
  border-inline-start: 2.6pt solid #4E8A5E; border-radius: 1.5mm;
  font-size: 10pt; color: #2F6B3F;
}

/* ---------- videos ---------- */
ul.videos { list-style: none; padding: 0; margin: 0 0 3mm 0; }
ul.videos li {
  border: 0.7pt solid #EADFD0; border-inline-start: 3pt solid #C08A4E;
  border-radius: 2mm; padding: 2.5mm 3.5mm; margin: 0 0 2.5mm 0; background: #FCFAF7;
}
ul.videos .v-title { font-weight: bold; color: #0D1526; }
ul.videos .v-dur {
  font-size: 9pt; color: #FFFFFF; background: #C08A4E;
  padding: 0.5mm 2mm; border-radius: 1mm; margin-inline-start: 4mm;
}
ul.videos .v-sum { display: block; font-size: 9.5pt; color: #4A5568; margin: 1mm 0; }
ul.videos .v-url { display: block; font-size: 8.5pt; color: #9A6631; direction: ltr; text-align: left; margin-top: 1mm; }

/* ---------- sources, figures, link ---------- */
.sources { padding-inline-start: 6mm; }
.src-label { display: block; font-weight: bold; color: #0D1526; }
.src-note { display: block; font-size: 9.5pt; color: #5F5A52; }
figure { margin: 0 0 3.2mm 0; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; max-height: 46mm; width: auto; border: 0.6pt solid #EFE4D6; border-radius: 2mm; padding: 1.5mm; background: #FFFFFF; }
figcaption { font-size: 9.5pt; color: #6B6157; margin-top: 1.5mm; }
.link { margin-top: 6mm; font-size: 9pt; color: #6B6157; }

section { break-inside: auto; }
.blk.keep { break-inside: avoid; }
.closing { break-inside: avoid; }
.review { break-inside: avoid; }
.review .rhint { font-size: 9.5pt; color: #6B6257; margin: 0 0 2mm 0; }
ol.rev { padding-inline-start: 7mm; list-style-type: arabic-indic; }
ol.rev li { margin: 0 0 1.8mm 0; break-inside: avoid; }
.warn { break-inside: avoid; }
p, li { orphans: 2; widows: 2; }
h2, h3 { break-after: avoid; }
table, .clause, figure, .warn { break-inside: avoid; }
.terms-sec { break-inside: avoid; }
p.link { break-before: avoid; }
table.grid { break-inside: auto; }
table.grid tr { break-inside: avoid; }
table.grid thead { display: table-header-group; }
.clause table.grid { break-inside: avoid; }
</style></head><body>
{{COVER}}
{{BODY}}
</body></html>
"""


def stamp_page_numbers(path, total_pages=None):
    """Draw «صفحة n / total» at the bottom of every page using Noto Naskh (digits only)."""
    try:
        from pypdf import PdfReader, PdfWriter
        from reportlab.pdfgen import canvas
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.colors import HexColor
        import io
    except Exception as exc:  # pragma: no cover
        print('page numbers skipped:', exc)
        return
    font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    if not os.path.exists(font_path):
        print('page numbers skipped: font missing')
        return
    pdfmetrics.registerFont(TTFont('Stamp', font_path))
    writer = PdfWriter(clone_from=path)
    total = total_pages or len(writer.pages)
    for index, page in enumerate(writer.pages):
        if index == 0:  # cover keeps its own layout
            continue
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=A4)
        c.setFont('Stamp', 9)
        c.setFillColor(HexColor('#9A6631'))
        label = '%s / %s' % (ar(index + 1), ar(total))
        c.drawCentredString(A4[0] / 2, 9 * 28.35 / 10, label)
        c.save()
        buf.seek(0)
        overlay = PdfReader(buf).pages[0]
        page.merge_page(overlay)
    with open(path, 'wb') as handle:
        writer.write(handle)


DRAWINGS = os.path.join(ROOT, 'public', 'drawings')
REF_RUN = re.compile(r'[\u0660-\u0669]+(?:[-\u2013][\u0660-\u0669]+)+')


def _expected_refs(topic, include_svg=True):
    """Every composite reference (e.g. 9-10, 9-23) the lesson is supposed to contain,
    taken from the content JSON and from the SVG drawings it uses."""
    found = set()

    def walk(o):
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, str):
            found.update(REF_RUN.findall(o))

    walk(topic)
    if not include_svg:
        return found
    for d in topic.get('drawings', []) or []:
        path = os.path.join(DRAWINGS, os.path.basename(d.get('src', '') or ''))
        try:
            with open(path, encoding='utf-8') as f:
                svg = f.read()
        except OSError:
            continue
        found.update(REF_RUN.findall(re.sub(r'<[^>]+>', ' ', svg)))
    return found


def check_refs(pdf_path, topic):
    """Post-generation guard: extract the PDF text and make sure no composite number
    came out reversed (9-23 printed as 23-9). Returns True when the file is clean."""
    try:
        res = subprocess.run(['pdftotext', '-layout', pdf_path, '-'],
                             capture_output=True, text=True)
    except FileNotFoundError:
        print('   CHECK skipped: pdftotext not available')
        return True
    if res.returncode != 0:
        print('   CHECK skipped: pdftotext failed: %s' % (res.stderr or '')[:200])
        return True
    expected = _expected_refs(topic)
    seen, reversed_refs, unknown = [], [], []
    for ref in REF_RUN.findall(res.stdout):
        if ref in seen:
            continue
        seen.append(ref)
        back = '-'.join(reversed(ref.split('-')))
        if back in expected and back != ref:
            # the same reference exists in the lesson the right way round, so this one is a reversal
            reversed_refs.append((ref, back))
        elif ref in expected:
            continue
        else:
            unknown.append(ref)
    print('   refs found: %d (%s)' % (len(seen), ', '.join(seen)))
    missing = [r for r in sorted(_expected_refs(topic, include_svg=False)) if r not in seen]
    if missing:
        print('   NOT IN PDF: %s' % ', '.join(missing))
    if reversed_refs:
        for got, want in reversed_refs:
            print('   REVERSED: %s in the PDF, expected %s' % (got, want))
    if unknown:
        print('   NOT IN CONTENT: %s' % ', '.join(unknown))
    if reversed_refs or missing:
        return False
    return True


def build(n):
    with open(os.path.join(CONTENT, '%d.json' % n), encoding='utf-8') as f:
        topic = json.load(f)
    with open(CHAPTERS, encoding='utf-8') as f:
        chapters = json.load(f)
    with open(VIDEOS, encoding='utf-8') as f:
        all_videos = json.load(f)
    videos = all_videos.get(str(n), []) or []
    topic['shown_n'] = seq_map().get(n, n)
    topic['file_n'] = n
    topic['plan_ref'] = plan_ref_map().get(n, '')
    chapter_title = ''
    for c in chapters:
        if c['n'] == topic.get('ch'):
            chapter_title = c['title']
    doc = lesson_html(topic, chapter_title, len(chapters), videos)
    os.makedirs(OUTDIR, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='utf-8') as tmp:
        tmp.write(doc)
        tmp_path = tmp.name
    out = os.path.join(OUTDIR, '%d.pdf' % n)
    cmd = ['google-chrome', '--headless=new', '--disable-gpu', '--no-sandbox',
           '--no-pdf-header-footer', '--virtual-time-budget=4000',
           '--print-to-pdf=' + out, 'file://' + tmp_path]
    res = subprocess.run(cmd, capture_output=True, text=True)
    ok = os.path.exists(out) and os.path.getsize(out) > 2000
    if ok:
        stamp_page_numbers(out)
        if not check_refs(out, topic):
            ok = False
    print('%s lesson %s -> %s (%s bytes)' % ('OK ' if ok else 'FAIL', n, out,
                                             os.path.getsize(out) if os.path.exists(out) else 0))
    if not ok:
        print(res.stdout[-800:])
        print(res.stderr[-800:])
    os.unlink(tmp_path)
    return ok


if __name__ == '__main__':
    nums = [int(x) for x in sys.argv[1:]] or list(range(1, 52))
    bad = [n for n in nums if not build(n)]
    sys.exit(1 if bad else 0)
