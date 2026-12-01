"""conv.py <card>...: raw/NN.bin -> NN.jpg (RGB), recorded in index.json"""
import json, os, sys
from PIL import Image
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import ST as WR  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
for c in sys.argv[1:]:
    d = os.path.join(WR, 'sup', c)
    ix = json.load(open(os.path.join(d, 'index.json')))
    n = 0
    for r in ix['photos']:
        if r.get('file'):
            n += 1
            continue
        b = os.path.join(d, 'raw', '%02d.bin' % r['i'])
        if not os.path.exists(b) or os.path.getsize(b) < 2000:
            r['error'] = 'download missing'
            continue
        try:
            im = Image.open(b).convert('RGB')
            p = os.path.join(d, '%02d.jpg' % r['i'])
            im.save(p, quality=92)
            r.update(file=p, size=im.size, downloaded=True)
            r.pop('error', None)
            n += 1
        except Exception as e:  # noqa
            r['error'] = 'not an image: ' + str(e)[:60]
    json.dump(ix, open(os.path.join(d, 'index.json'), 'w'), indent=1, ensure_ascii=False)
    print(c, n, '/', len(ix['photos']))
