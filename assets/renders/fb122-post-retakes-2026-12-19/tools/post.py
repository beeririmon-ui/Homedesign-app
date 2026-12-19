"""MOCK38: the studio post on QA's passed Gemini retakes (qa/qa-fb122-retakes-2026-12-19.json): studio.from_raw + check2.py 2.1.
One run per unique src file; results keyed by QA id (a shared still serves every id that QA passed with it)."""
import json, os, sys, subprocess
from concurrent.futures import ProcessPoolExecutor
REPO = '/home/user/homedesign-app'
TOOLS = f'{REPO}/assets/renders/tools/stills'
ST = os.path.join(os.environ['HD_SCRATCH'], 'stills')
LAMP = ('pendant', 'sconce', 'lamp', 'light')

def gate(r, slot):
    lim = 1.5 if any(k in slot for k in LAMP) else 1.0
    bad = []
    bl = r['backdrop_lab']
    if abs(bl[0] - 92) > 1 or abs(bl[1] - 1) > 1 or abs(bl[2] - 7) > 1: bad.append(f'backdrop {bl}')
    for side in ('up', 'left'):
        h = r['halo_by_side'].get(side)
        if h and h['dL_p99'] > lim: bad.append(f'halo {side} dL p99 {h["dL_p99"]}')
    if r['product_rmax'] > 0.46: bad.append(f'product r {r["product_rmax"]}')
    if r['shadow_rmax_p999'] > 0.48: bad.append(f'shadow r {r["shadow_rmax_p999"]}')
    if not (0.68 <= r['fill'] <= 0.76): bad.append(f'fill {r["fill"]}')
    if abs(r['centre'][0] - 0.5) > 0.02 or abs(r['centre'][1] - 0.5) > 0.02: bad.append(f'centre {r["centre"]}')
    return bad

def one(src):
    stem = os.path.basename(src)[:-4]
    slot = stem.split('-studio-still-')[1].rsplit('-', 1)[0]
    kind = 'pendant' if 'pendant' in slot else 'flat'
    out = f'{ST}/out/{stem}.png'
    code = ("import sys; sys.path.insert(0, %r); import studio, numpy as np; from PIL import Image; "
            "r, mo = studio.from_raw(%r, %r, %r); Image.fromarray((mo*255).astype(np.uint8)).save(%r)") % (TOOLS, f'{REPO}/{src}', out, kind, out.replace('.png', '-mask.png'))
    p = subprocess.run(['python3.12', '-I', '-B', '-c', code], capture_output=True, text=True)
    if p.returncode: return src, {'ok': False, 'why': 'studio.py: ' + p.stderr.strip().splitlines()[-1][:120]}
    c = subprocess.run(['python3.12', '-I', '-B', f'{TOOLS}/check2.py', stem, out, 'all'], capture_output=True, text=True, env=os.environ)
    if c.returncode: return src, {'ok': False, 'why': 'check2.py: ' + c.stderr.strip().splitlines()[-1][:120]}
    r = json.loads(c.stdout.strip().splitlines()[-1])
    bad = gate(r, slot)
    return src, {'ok': not bad, 'why': '; '.join(bad), 'check': {k: r[k] for k in ('backdrop_lab', 'halo_by_side', 'product_rmax', 'shadow_rmax_p999', 'fill', 'centre')}, 'out': out}

if __name__ == '__main__':
    os.makedirs(f'{ST}/out', exist_ok=True)
    qa = json.load(open(f'{REPO}/qa/qa-fb122-retakes-2026-12-19.json'))
    extra = sys.argv[3].split(',') if len(sys.argv) > 3 else []
    srcs = sorted({v['src_path'] for j, v in qa.items() if v.get('verdict') == 'pass' or j in extra})
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 6) as ex:
        res = dict(ex.map(one, srcs))
    json.dump(res, open(sys.argv[1], 'w'), indent=1)
    print(len(srcs), 'processed;', sum(v['ok'] for v in res.values()), 'clear check2')
