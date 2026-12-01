#!/usr/bin/env python3
"""Unpack sources delivered under src/_incoming/.

The GitHub API takes file contents inline, and the app template is ~140 KB, so
updates arrive gzipped and base64-encoded. This step turns them back into plain,
readable sources and removes the transport file, so the repository only ever
holds the real thing.

src/_incoming/app_template.html.gz.b64  ->  src/app_template.html
src/_incoming/data/i18n.json.gz.b64     ->  src/data/i18n.json
"""
import base64, gzip, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INBOX = os.path.join(ROOT, 'src', '_incoming')
SUFFIX = '.gz.b64'

if not os.path.isdir(INBOX):
    print('no src/_incoming, nothing to unpack')
    sys.exit(0)

found = 0
for dirpath, _dirs, files in os.walk(INBOX):
    for name in sorted(files):
        if not name.endswith(SUFFIX):
            continue
        src = os.path.join(dirpath, name)
        rel = os.path.relpath(src, INBOX)[:-len(SUFFIX)]
        dst = os.path.join(ROOT, 'src', rel)

        text = open(src, encoding='utf-8').read()
        # a leading comment line keeps the payload from looking like bare base64
        body = ''.join(ln for ln in text.splitlines() if not ln.startswith('#'))
        raw = gzip.decompress(base64.b64decode(body))

        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'wb').write(raw)
        os.remove(src)
        print('unpacked %s -> src/%s (%d bytes)' % (name, rel, len(raw)))
        found += 1

# leave no empty directories behind
for dirpath, _dirs, files in os.walk(INBOX, topdown=False):
    if not os.listdir(dirpath):
        os.rmdir(dirpath)

print('unpacked %d file(s)' % found)
