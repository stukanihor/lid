#!/usr/bin/env python3
"""Unpack sources delivered under src/_incoming/.

The GitHub API takes file contents inline, and the app template is ~140 KB, so
updates arrive gzipped and base64-encoded. This step turns them back into plain,
readable sources and removes the transport file, so the repository only ever
holds the real thing.

A delivered file lands at the matching path under src/. Three kinds are
understood, and any of them may arrive wrapped in .gz.b64:

  app_template.html              ->  replaces src/app_template.html
  app_template.html.patch        ->  unified diff applied to it
  data/i18n.overlay.json         ->  merged into src/data/i18n.json
"""
import base64, gzip, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INBOX = os.path.join(ROOT, 'src', '_incoming')
SUFFIX = '.gz.b64'

if not os.path.isdir(INBOX):
    print('no src/_incoming, nothing to unpack')
    sys.exit(0)

def merge(into, patch):
    for k, v in patch.items():
        if isinstance(v, dict) and isinstance(into.get(k), dict):
            merge(into[k], v)
        else:
            into[k] = v


# pass 1: anything delivered gzipped and base64-encoded becomes a plain file
# here in the inbox, so pass 2 sees it as if it had been sent as text. Text can
# lose its backslash escapes on the way in; base64 cannot.
for dirpath, _dirs, files in os.walk(INBOX):
    for name in sorted(files):
        if not name.endswith(SUFFIX):
            continue
        src = os.path.join(dirpath, name)
        dst = src[:-len(SUFFIX)]
        text = open(src, encoding='utf-8').read()
        # a leading comment line keeps the payload from looking like bare base64
        body = ''.join(ln for ln in text.splitlines() if not ln.startswith('#'))
        open(dst, 'wb').write(gzip.decompress(base64.b64decode(body)))
        os.remove(src)
        print('decoded %s' % name)

# pass 2: put every delivered file where it belongs
found = 0
for dirpath, _dirs, files in os.walk(INBOX):
    for name in sorted(files):
        src = os.path.join(dirpath, name)
        rel = os.path.relpath(src, INBOX)

        if name.endswith('.patch'):
            # unified diff against the file of the same name
            dst = os.path.join(ROOT, 'src', rel[:-len('.patch')])
            if not os.path.exists(dst):
                sys.exit('patch %s has nothing to apply to (%s missing)' % (name, dst))
            r = subprocess.run(['patch', '--batch', '--forward', '--strip=0', dst, src],
                               capture_output=True, text=True)
            if r.returncode != 0:
                sys.exit(' '.join(['patch', name, 'did not apply:', r.stdout, r.stderr]))
            print('patched src/%s' % rel[:-len('.patch')])

        elif name.endswith('.overlay.json'):
            # shallow-merged changes for a JSON source
            dst = os.path.join(ROOT, 'src', rel[:-len('.overlay.json')] + '.json')
            if not os.path.exists(dst):
                sys.exit('overlay %s has nothing to merge into (%s missing)' % (name, dst))
            base = json.load(open(dst, encoding='utf-8'))
            merge(base, json.load(open(src, encoding='utf-8')))
            # deterministic shape: top level keeps its order, each group is sorted,
            # so the same inputs always produce the same bytes
            for k, v in base.items():
                if isinstance(v, dict):
                    base[k] = dict(sorted(v.items()))
            open(dst, 'w', encoding='utf-8').write(
                json.dumps(base, ensure_ascii=False, separators=(',', ':')))
            print('merged %s into src/%s' % (name, rel[:-len('.overlay.json')] + '.json'))

        else:
            # a whole source file, sent as-is
            dst = os.path.join(ROOT, 'src', rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(open(src, 'rb').read())
            print('placed src/%s (%d bytes)' % (rel, os.path.getsize(dst)))

        os.remove(src)
        found += 1

# leave no empty directories behind
for dirpath, _dirs, files in os.walk(INBOX, topdown=False):
    if not os.listdir(dirpath):
        os.rmdir(dirpath)

print('unpacked %d file(s)' % found)
