import json, os, sys, time, urllib.request, urllib.error, io
from PIL import Image
K = os.environ['SANGTAO_API_KEY']; OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
STYLE = ("Flat vector illustration of {d}. Simple cartoon style like a health infographic, thin brown outlines, "
         "warm soft colors, single centered subject, no text, no letters, no border.")
API = 'https://api.sangtao.ai/v2/images/generations'
UA = {'User-Agent': 'curl/8.5.0'}
def call(url, body=None):
    for a in range(4):
        try:
            req = urllib.request.Request(url, json.dumps(body).encode() if body else None,
                                         {'X-Api-Key': K, 'Content-Type': 'application/json', **UA})
            return json.load(urllib.request.urlopen(req, timeout=60))
        except urllib.error.HTTPError as e:
            if e.code < 500 and e.code != 429: return {'success': False, 'error': f'{e.code} {e.read()[:200]}'}
            time.sleep(4 * (a + 1))
    return {'success': False, 'error': 'retries exhausted'}
items = json.load(open(sys.argv[1])); jobs = {}
for it in items:
    if os.path.exists(f"{OUT}/{it['name']}.png"): continue
    r = call(API, {'model': 'gpt-image-latest', 'prompt': STYLE.format(d=it['desc']), 'aspectRatio': '1:1',
                   'resolution': '1k', 'requireTransparent': True, 'idempotencyKey': 'v3-' + it['name']})
    if r.get('success'): jobs[it['name']] = r['data']['jobId']
    else: print(it['name'], 'submit fail', r)
for _ in range(120):
    for n, j in list(jobs.items()):
        r = call(f'{API}/{j}')
        if not r.get('success'): continue
        d = r['data']; st = str(d.get('status')).lower()
        if st == 'complete':
            png = urllib.request.urlopen(urllib.request.Request(d['resultUrl'], headers=UA), timeout=60).read()
            im = Image.open(io.BytesIO(png)).convert('RGBA'); bb = im.getchannel('A').getbbox()
            (im.crop(bb) if bb else im).save(f'{OUT}/{n}.png'); print(n, 'ok'); del jobs[n]
        elif st == 'error': print(n, 'ERROR', d.get('failureKind')); del jobs[n]
    if not jobs: break
    time.sleep(5)
print('pending:', list(jobs))
