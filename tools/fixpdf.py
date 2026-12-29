#!/usr/bin/env python3
"""Safety net for the lesson PDFs (see gen/pdf_lesson.py, the real generator).

One pass over any PDF this course produces, fixing three template defects:

  1. no issue date printed anywhere (footer or cover)
  2. the lesson-page link is plain ASCII /course-videos/t/<topic id>, pointing at
     the lesson's own topic, never at its number in the plan
  3. optionally, the video line for a lesson whose master is published

  python3 tools/fixpdf.py --in lessons/22.pdf --out /tmp/22.pdf --topic 22

Use it on a batch only when the generator has not been rebuilt yet; the
generator itself carries these rules.
"""
import argparse
import re
import pymupdf

AR = '٠١٢٣٤٥٦٧٨٩'
SERIF = '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf'
NASKH = '/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf'


def _spans(page):
    for b in page.get_text('rawdict')['blocks']:
        if b['type'] != 0:
            continue
        for l in b['lines']:
            for s in l['spans']:
                yield l, s


def _chars(s):
    return s.get('chars', [])


def _txt(s):
    return ''.join(c['c'] for c in _chars(s))


def drop_dates(doc, log):
    n = 0
    for page in doc:
        rects = []
        for line, s in _spans(page):
            if 'ديسمبر' in _txt(s):
                rects.append(pymupdf.Rect(line['bbox']))
        for r in rects:
            page.add_redact_annot(r, fill=False)
            n += 1
        if rects:
            page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE)
    log.append(f'dates removed: {n}')
    return n


def fix_url(doc, topic, log):
    """Rewrite the lesson-page URL as one ASCII run pointing at the topic id."""
    fixed = 0
    url_re = re.compile(r'course-videos/t/?$')
    for page in doc:
        plan = []          # (rects, insert_at, color, size, text)
        for line, s in _spans(page):
            if 'صفحة الدرس' not in _txt(s):
                continue
            chars = s['chars']
            i = 0
            while i < len(chars) and (chars[i]['c'] in AR or chars[i]['c'].isdigit()):
                i += 1
            digit_rects = [pymupdf.Rect(c['bbox']) for c in chars[:i]]
            rest = chars[i:]
            label_x0 = rest[0]['bbox'][0] if rest else s['bbox'][0]
            label_y0 = s['origin'][1]
            color, size = s['color'], s['size']
            # spans of the URL run: same line, left of the label, no Arabic
            urlish = []
            for l2, s2 in _spans(page):
                t2 = _txt(s2)
                if not t2 or any('\u0600' <= ch <= '\u06ff' for ch in t2):
                    continue
                if abs(s2['origin'][1] - label_y0) > 1.0:
                    continue
                if s2['bbox'][2] <= label_x0 + 1.0:
                    urlish.append((s2['bbox'][0], s2, t2))
            if not urlish:
                continue
            urlish.sort(key=lambda x: x[0])
            url = ''.join(t for _, _, t in urlish)
            url = url.replace('\u202a', '').replace('\u202b', '').replace('\u202c', '')
            m = re.match(r'(https?://.+?/course-videos/t/)[0-9\u0660-\u0669]*', url)
            if not m:
                continue
            new_url = m.group(1) + str(topic)
            rects = [pymupdf.Rect(s2['bbox']) for _, s2, _ in urlish] + digit_rects
            plan.append((rects, label_x0, label_y0, color, size, new_url))
        if not plan:
            continue
        for rects, *_ in plan:
            for r in rects:
                page.add_redact_annot(r, fill=False)
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE)
        for _, label_x0, label_y0, color, size, new_url in plan:
            fnt = pymupdf.Font(fontname='tiro')
            w = fnt.text_length(new_url, fontsize=size)
            rgb = (((color >> 16) & 255) / 255, ((color >> 8) & 255) / 255, (color & 255) / 255)
            page.insert_text((label_x0 - w - 0.5, label_y0), new_url,
                             fontsize=size, color=rgb,
                             fontname='tiro')
            fixed += 1
    log.append(f'urls rewritten: {fixed}')
    return fixed


def fix_video(doc, text, log):
    done = 0
    for page in doc:
        target = None
        color = size = 0
        for line, s in _spans(page):
            if 'لسه مش جاهزة' in _txt(s):
                target = line
                color, size = s['color'], s['size']
        if not target:
            continue
        rect = pymupdf.Rect(target['bbox'])
        for line, s in _spans(page):
            r = pymupdf.Rect(line['bbox'])
            if r.y0 >= rect.y0 - 1 and r.y1 <= rect.y1 + 24 and r.x0 >= rect.x0 - 80:
                rect |= r
        page.add_redact_annot(rect, fill=False)
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE)
        html = (f'<div style="font-family:Naskh;font-size:{size}pt;'
                f'color:rgb({(color >> 16) & 255},{(color >> 8) & 255},{color & 255});'
                f'direction:rtl;text-align:right;line-height:1.35">{text}</div>')
        page.insert_htmlbox(rect, html,
                            css=f'@font-face{{font-family:Naskh;src:url({NASKH});}}')
        done += 1
    log.append(f'video lines replaced: {done}')
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--in', dest='src', required=True)
    ap.add_argument('--out', dest='dst', required=True)
    ap.add_argument('--topic', type=int, required=True)
    ap.add_argument('--video-text')
    ap.add_argument('--no-dates', action='store_true')
    ap.add_argument('--no-url', action='store_true')
    a = ap.parse_args()
    doc = pymupdf.open(a.src)
    log = []
    if not a.no_dates:
        drop_dates(doc, log)
    if not a.no_url:
        fix_url(doc, a.topic, log)
    if a.video_text:
        fix_video(doc, a.video_text, log)
    doc.save(a.dst, garbage=3, deflate=True)
    print(a.dst, '|', '; '.join(log))


if __name__ == '__main__':
    main()
