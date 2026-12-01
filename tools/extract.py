#!/usr/bin/env python3
"""Recover the big data blobs from a previously built index.html.

They are byte-identical in every build, so the first workflow run lifts them out
of the page that is already committed instead of asking anyone to upload 5 MB.
Files that already exist are left alone.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'src', 'data')
PAGE = os.path.join(ROOT, 'index.html')
BLOBS = [('qdata', 'questions.json'), ('imgdata', 'images.json'),
         ('i18ndata', 'i18n.json'), ('fontdata', 'fonts.json')]

TPL = os.path.join(ROOT, 'src', 'app_template.html')
SLOTS = {'qdata': '__Q__', 'imgdata': '__IMG__', 'i18ndata': '__I18N__', 'fontdata': '__FONT__'}

missing = [(sid, fn) for sid, fn in BLOBS if not os.path.exists(os.path.join(DATA, fn))]
need_tpl = not os.path.exists(TPL)
if not missing and not need_tpl:
    print('sources already present, nothing to extract')
    sys.exit(0)
if not os.path.exists(PAGE):
    sys.exit('nothing to recover from: index.html is not there')

os.makedirs(DATA, exist_ok=True)
page = open(PAGE, encoding='utf-8').read()
found = {}
for sid, _fn in BLOBS:
    m = re.search(r'(<script type="application/json" id="%s">)(.*?)(</script>)' % sid, page, re.S)
    if not m:
        sys.exit('could not find the %s blob in index.html' % sid)
    found[sid] = m

for sid, fn in missing:
    body = found[sid].group(2).strip()
    json.loads(body)                       # refuse to write anything but valid JSON
    open(os.path.join(DATA, fn), 'w', encoding='utf-8').write(body)
    print('recovered %s (%d bytes)' % (fn, len(body)))

if need_tpl:
    # the page minus its data blobs is exactly the template
    tpl = page
    for sid, _fn in sorted(BLOBS, key=lambda p: -found[p[0]].start(2)):
        m = found[sid]
        tpl = tpl[:m.start(2)] + SLOTS[sid] + tpl[m.end(2):]
    open(TPL, 'w', encoding='utf-8').write(tpl)
    print('recovered app_template.html (%d bytes)' % len(tpl))
