"""Nano Banana 3 image call. Usage:
gen2.py <repo-root> <out.png> <prompt-file> [--aspect 16:9] [--size 2K] [--bg transparent] [--in image.png] [--think high]
Saves every returned image (out.png, out-1.png, ...). Never prints the key."""
import argparse, base64, json, sys, urllib.request
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('root'); ap.add_argument('out'); ap.add_argument('prompt')
ap.add_argument('--aspect'); ap.add_argument('--size'); ap.add_argument('--bg'); ap.add_argument('--inp', action='append'); ap.add_argument('--think')
a = ap.parse_args()
key = ''
for line in (Path(a.root) / '.env').read_text().splitlines():
    if line.startswith('GEMINI_API_KEY='):
        key = line.split('=', 1)[1].strip().strip('"\'')
parts = []
for f in a.inp or []:
    parts.append({'inlineData': {'mimeType': 'image/png', 'data': base64.b64encode(Path(f).read_bytes()).decode()}})
parts.append({'text': Path(a.prompt).read_text()})
ic = {}
if a.aspect: ic['aspectRatio'] = a.aspect
if a.size: ic['imageSize'] = a.size
if a.bg: ic['background'] = a.bg
gc = {'responseModalities': ['IMAGE']}
if ic: gc['imageConfig'] = ic
if a.think: gc['thinkingConfig'] = {'thinkingLevel': a.think}
req = urllib.request.Request(
    'https://generativelanguage.googleapis.com/v1beta/models/gemini-nano-banana-3:generateContent',
    data=json.dumps({'contents': [{'parts': parts}], 'generationConfig': gc}).encode(),
    headers={'x-goog-api-key': key, 'content-type': 'application/json'})
try:
    with urllib.request.urlopen(req, timeout=420) as r:
        d = json.load(r)
except urllib.error.HTTPError as err:
    print('HTTP', err.code, ' '.join(err.read().decode().split())[:500]); sys.exit(1)
n = 0
for cand in d.get('candidates', []):
    for part in (cand.get('content') or {}).get('parts', []):
        if 'inlineData' in part and not part.get('thought'):
            p = Path(a.out) if n == 0 else Path(a.out).with_stem(Path(a.out).stem + f'-{n}')
            p.write_bytes(base64.b64decode(part['inlineData']['data'])); n += 1
            print('saved', p.name, part['inlineData'].get('mimeType'), p.stat().st_size)
        elif 'text' in part and not part.get('thought'):
            print('text:', part['text'][:200])
if not n: print('no image:', json.dumps(d)[:600])
print('tokens:', d.get('usageMetadata', {}).get('totalTokenCount'))
