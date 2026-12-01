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

missing = [(sid, fn) for sid, fn in BLOBS if not os.path.exists(os.path.join(DATA, fn))]
if not missing:
    print('all data files present, nothing to extract')
    sys.exit(0)
if not os.path.exists(PAGE):
    sys.exit('missing %s and no index.html to recover them from' %
             ', '.join(fn for _, fn in missing))

os.makedirs(DATA, exist_ok=True)
page = open(PAGE, encoding='utf-8').read()
for sid, fn in missing:
    m = re.search(r'<script type="application/json" id="%s">(.*?)</script>' % sid, page, re.S)
    if not m:
        sys.exit('could not find the %s blob in index.html' % sid)
    body = m.group(1).strip()
    json.loads(body)                       # refuse to write anything but valid JSON
    open(os.path.join(DATA, fn), 'w', encoding='utf-8').write(body)
    print('recovered %s (%d bytes)' % (fn, len(body)))
