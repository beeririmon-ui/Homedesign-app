"""plate camera-hold test (owner decision 2026-12-17: Gemini test <= $2, then var2). Spend goes to the ledger as TEST-* ids."""
import sys, os, json, base64, cv2, numpy as np
sys.path.insert(0, '/home/user/homedesign-app/scripts/render')
os.chdir('/home/user/homedesign-app')
import gemini_run as g, masks
CFG = g.CFG
L = g.Ledger(g.C.rp(CFG['ledger_file']))
CAP = 2.0 + 18.35 - 0.01
jobs = {}
for l in open('status/render-jobs.json'):
    for jid in ('R-boho-master-MB0-plate-all-0', 'R-japandi-master-MB1-plate-all-0'):
        if l.startswith(f'{{"id":"{jid}"'): jobs[jid] = json.loads(l.strip().rstrip(','))
OUT = '/tmp/claude-0/s/100825359818/scratchpad/ptest'
def arch(j):
    f = j['prompt']['filled']; a = f.split('Empty ', 1)[1].split('\nLight:')[0]
    return 'Empty ' + a
EDIT = ("Edit this image. It is a flat clay render of a real room taken from the exact camera position we need. "
        "Turn it into a photoreal interior photograph by re-surfacing every plane with real materials and soft daylight. "
        "This is a re-texture, not a new picture: keep the camera, the lens, the framing and every edge exactly where they are; "
        "the bed, walls, window, floor line and ceiling line stay at the same pixels; do not zoom out, do not widen the view, "
        "do not move the camera back, do not recompose. If the view feels close or cropped, keep it close and cropped. ")
EDGE = ("Image 1 is a flat clay render of the room from the exact camera we need; image 2 is its line drawing. "
        "Make a photoreal interior photograph in which every wall corner, the floor line, the window and the furniture edges "
        "lie exactly on the lines of image 2, at the same pixels. Same camera, same lens, same framing: do not zoom out, "
        "widen, move back or recompose; if the view is close or cropped, keep it so. ")
TAIL = (" No product, no lamp lit, no objects on any surface. Bright soft daylight, 24 mm, level camera, straight verticals. "
        "Photoreal editorial interior, no people, no text.")
def edges(clay, out):
    im = cv2.imread(clay); e = cv2.Canny(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), 20, 60)
    e = cv2.dilate(e, np.ones((3, 3), np.uint8)); w = np.full_like(im, 255); w[e > 0] = 0; cv2.imwrite(out, w); return out
runs = [('X-nb2', 'nano-banana-2', 'X'), ('XL-nb2', 'nano-banana-2', 'XL')]
sys.path.insert(0, '/tmp/claude-0/s/100825359818/scratchpad/v2'); import lines as LN
res = {}
for jid, j in jobs.items():
    clay = g.expand(j['output']).rsplit('/', 1)[0] + '/clay/guide-plate.png'
    for tag, mk, tech in runs:
        tid = f'TEST-{tag}-{jid}'
        model = CFG['models'][mk]['id']
        size = '2K'; pr = CFG['prices_usd'][model]
        look = [i['path'] for i in j['inputs'] if i.get('path')]
        imgs = [clay] + (look if tech == 'XL' else [])
        co = 'Every line stays where image 1 draws it (x, y = fractions of the frame from the top-left):\n' + '\n'.join('- ' + l for l in LN.lines(os.path.dirname(clay), j['frame'])) + '\n'
        lk = 'Image 2 gives only the look of the same house (light, materials, colours); do not copy its camera, window, furniture or objects. ' if tech == 'XL' else ''
        est = round(pr['out'][size] + (len(imgs) * 1120 + 900) * pr['in_per_mtok'] / 1e6, 4)
        if L.d['spent_usd'] + est > CAP: print('cap stop'); break
        prompt = EDIT + lk + co + arch(j) + TAIL
        payload = dict(model=model, input=[dict(type='text', text=prompt)] + [dict(type='image', mime_type='image/png', data=g._b64(p)) for p in imgs],
                       response_modalities=['image'], response_format=dict(type='image', aspect_ratio='16:9', image_size=size))
        L.set(tid, state='sending', model=model, cost_usd=est, attempts=1, started=g.now(), note='plate camera test (owner: Gemini test <= $2)')
        try:
            img, resp = g.call(model, payload)
        except Exception as e:
            L.set(tid, state='failed-billed', note=g._redact(str(e))[:200]); print(tid, 'ERR', g._redact(str(e))[:200]); continue
        o = f'{OUT}/{tid}.png'; open(o, 'wb').write(img)
        ef = masks.edgefit(o, clay); L.set(tid, state='generated' if ef['gate'] == 'pass' else 'gate-fail', output=o, gates=dict(camera_fit=ef))
        res[tid] = ef; print(tid, ef, flush=True)
print('spent', L.d['spent_usd'])
