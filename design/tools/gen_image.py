"""Nano Banana 3 image call.

Usage:
    python3 -I design/tools/gen_image.py <repo-root> <out.png> <prompt-file>
        [--aspect 16:9] [--size 2K] [--bg transparent] [--inp image] [--think high]

Reads GEMINI_API_KEY from <repo-root>/.env and never prints it. Saves every returned
image as out.png, out-1.png, out-2.png, and so on. Pass --inp once per input image
(JPEG, PNG, or WebP). Exits with status 1 when the call fails or returns no image.
"""
import argparse, base64, json, sys, urllib.error, urllib.request
from pathlib import Path

MODEL = 'gemini-nano-banana-3'


def mime_of(data: bytes, name: str) -> str:
    """Return the image MIME type from the file's magic bytes."""
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        return 'image/png'
    if data[:3] == b'\xff\xd8\xff':
        return 'image/jpeg'
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return 'image/webp'
    sys.exit(f'unsupported input image (not JPEG, PNG, or WebP): {name}')


ap = argparse.ArgumentParser()
ap.add_argument('root'); ap.add_argument('out'); ap.add_argument('prompt')
ap.add_argument('--aspect'); ap.add_argument('--size'); ap.add_argument('--bg')
ap.add_argument('--inp', action='append'); ap.add_argument('--think')
a = ap.parse_args()
key = ''
for line in (Path(a.root) / '.env').read_text().splitlines():
    if line.startswith('GEMINI_API_KEY='):
        key = line.split('=', 1)[1].strip().strip('"\'')
if not key:
    sys.exit('GEMINI_API_KEY is not set in the repo .env')
parts = []
for f in a.inp or []:
    data = Path(f).read_bytes()
    parts.append({'inlineData': {'mimeType': mime_of(data, f), 'data': base64.b64encode(data).decode()}})
parts.append({'text': Path(a.prompt).read_text()})
ic = {}
if a.aspect: ic['aspectRatio'] = a.aspect
if a.size: ic['imageSize'] = a.size
if a.bg: ic['background'] = a.bg
gc = {'responseModalities': ['IMAGE']}
if ic: gc['imageConfig'] = ic
if a.think: gc['thinkingConfig'] = {'thinkingLevel': a.think}
req = urllib.request.Request(
    f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent',
    data=json.dumps({'contents': [{'parts': parts}], 'generationConfig': gc}).encode(),
    headers={'x-goog-api-key': key, 'content-type': 'application/json'})
try:
    with urllib.request.urlopen(req, timeout=420) as r:
        d = json.load(r)
except urllib.error.HTTPError as err:
    print('HTTP', err.code, ' '.join(err.read().decode().split())[:500]); sys.exit(1)
except (urllib.error.URLError, TimeoutError) as err:
    print('request failed:', err); sys.exit(1)
n = 0
for cand in d.get('candidates', []):
    for part in (cand.get('content') or {}).get('parts', []):
        if 'inlineData' in part and not part.get('thought'):
            p = Path(a.out) if n == 0 else Path(a.out).with_stem(Path(a.out).stem + f'-{n}')
            p.write_bytes(base64.b64decode(part['inlineData']['data'])); n += 1
            print('saved', p.name, part['inlineData'].get('mimeType'), p.stat().st_size)
        elif 'text' in part and not part.get('thought'):
            print('text:', part['text'][:200])
print('tokens:', d.get('usageMetadata', {}).get('totalTokenCount'))
if not n:
    print('no image:', json.dumps(d)[:600]); sys.exit(1)
