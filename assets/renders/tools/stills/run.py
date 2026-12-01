"""run.py <room> [slot...]: for each spec item with a raw and a matte: the post (studio.py from_matte), the optional colour fix, defringe,
flatten, and the 2.1 check against its SKU photo. Outputs out/<room>__<slot>.png (+ -mask, -alpha, .json, -check.json). Prints one line each."""
import json, os, sys, subprocess, glob
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import ST  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
HERE = _o.path.dirname(_o.path.abspath(__file__))
room = sys.argv[1]; only = sys.argv[2:]
spec = json.load(open(f'{ST}/spec/{room}.json'))
def sh(*a):
    a = (_o.path.join(HERE, a[0][len('tools/'):]) if a[0].startswith('tools/') else a[0],) + tuple(a[1:])   # the tools live in the repo now
    r = subprocess.run(['python3.12', '-I', '-B', *a], capture_output=True, text=True, cwd=ST)
    if r.returncode: print('ERR', a[0], r.stderr[-400:])
    return r.stdout
for it in spec['items']:
    s = it['slot']
    if only and s not in only: continue
    raws = sorted(glob.glob(f'{ST}/raw/{room}/{s}-r[0-9]*.*'))
    raw = it.get('raw') and f"{ST}/raw/{room}/{it['raw']}" or (raws[-1] if raws else None)
    matte = f'{ST}/raw/{room}/{s}-matte.png'
    if not raw or not os.path.exists(matte):
        print(s, 'missing raw or matte'); continue
    stem = f'{room}__{s}'; out = f'{ST}/out/{stem}.png'
    for f in [x for x in glob.glob(f'{ST}/out/{stem}-*.json') if not x.endswith('-fixspec.json')] + glob.glob(f'{ST}/out/pre/{stem}.png'): os.remove(f)
    kind = it.get('kind', 'flat'); fill = str(it.get('fill', 0.72))
    if it.get('tpx'):
        code = ("import sys,json; sys.path.insert(0,'tools'); import studio as S; r,m=S.from_matte(%r,%r,%r,%r,%s,tuple(%r)); "
                "r.update(raw=%r,kind=%r,t_px=%r); json.dump(r,open(%r,'w'),indent=1)") % (raw, matte, out, kind, fill, it['tpx'], os.path.basename(raw), kind, it['tpx'], out.replace('.png', '.json'))
        code = code.replace("sys.path.insert(0,'tools')", 'sys.path.insert(0, %r)' % HERE)
        subprocess.run(['python3.12', '-I', '-B', '-c', code], cwd=ST)
    else:
        sh('tools/studio.py', 'matte', raw, matte, out, kind, fill)
    if it.get('fix'):
        json.dump(it['fix'], open(f'{ST}/out/{stem}-fixspec.json', 'w')); sh('tools/fix.py', stem)
    sh('tools/defringe.py', stem); sh('tools/flatten.py', stem)
    ix = json.load(open(f"{ST}/sup/{it['card']}/index.json"))['photos']
    sku = [r['file'] for r in ix if r['url'] == it['ref'][0] and r.get('file')]
    c = json.loads(sh('tools/check2.py', stem, sku[0], it.get('sel', 'all')) or '{}')
    p = json.load(open(f'{ST}/out/{stem}.json'))
    print(f"{s:20s} raw={os.path.basename(raw)} touch={p.get('touches_border')} dEx={c.get('de00_exposure_matched')} edge={c.get('edge_10_90_px')} r={c.get('product_rmax')} sh={c.get('shadow_rmax_p999')} lighter={c.get('ring_px_lighter_1L')} upleft={min((v['dL_p50'] for k, v in c.get('halo_by_side', {}).items() if k in ('up', 'left')), default=None)}")
