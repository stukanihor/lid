#!/usr/bin/env python3
"""Assemble index.html from the template and the data files."""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src')
SLOTS = [('__Q__', 'questions.json'), ('__IMG__', 'images.json'),
         ('__I18N__', 'i18n.json'), ('__FONT__', 'fonts.json')]

page = open(os.path.join(SRC, 'app_template.html'), encoding='utf-8').read()
for slot, fn in SLOTS:
    if slot not in page:
        sys.exit('template has no %s placeholder' % slot)
    path = os.path.join(SRC, 'data', fn)
    if not os.path.exists(path):
        sys.exit('missing %s — run tools/extract.py first' % path)
    body = open(path, encoding='utf-8').read().strip()
    json.loads(body)
    page = page.replace(slot, body, 1)

out = os.path.join(ROOT, 'index.html')
open(out, 'w', encoding='utf-8').write(page)
print('built index.html (%d bytes)' % len(page))
