"""MOCK39: the studio post again on every still on the site (MOCK37 fb122-post-2026-12-18, MOCK38 fb122-post-retakes-2026-12-19),
now with studio.from_raw's border fade (the cast shadow and the backdrop fade softly to the 92/1/7 field toward the raw frame's
border, and the code mask's cut through the shadow is softened), plus the MOCK38 ids check2 failed on shadow r and the
bedside-sconces-2 pair dropped for its hard block. The same mask, framing and colour fixes (the 3 MOCK38 colourfix2 records,
replayed to their recorded targets); then check2.py spec 2.1 with the same gate and the new edge checks.
  HD_SCRATCH=<scratch> python3.12 -I -B post.py <result.json> [workers]"""
import json, os, sys, subprocess, shutil, hashlib
from concurrent.futures import ProcessPoolExecutor
REPO = '/home/user/homedesign-app'
TOOLS = f'{REPO}/assets/renders/tools'
ST = os.path.join(os.environ['HD_SCRATCH'], 'stills')
P37 = f'{REPO}/assets/renders/fb122-post-2026-12-18'
P38 = f'{REPO}/assets/renders/fb122-post-retakes-2026-12-19'
HERE = os.path.dirname(os.path.abspath(__file__))
LAMP = ('pendant', 'sconce', 'lamp', 'light')
RAW_EDGE_MAX = 1.0
SCONCES = 'R-modern-country-master-studio-still-bedside-sconces-2'
CUSHION = 'R-boho-boy-studio-still-cushions-1'
# MOCK39: a still whose code mask needs a recipe. The cream tassel cushion (boho-a, cell 4 of row 1): the backdrop-model mask lost
# the lit left of a cream cushion on the cream (a torn matte) and took the floor in; the weave's texture finds the body (protect,
# eroded 15 px so the true edge stays the colour mask's and GrabCut's), the mask is kept within 9 px of it (the floor stays
# backdrop), and the smooth on-hue rim outside the body's core is dropped. Without the floor the square cushion's corners reach
# the circle: fill 0.68 and the frame moved 1.9% left, 1.6% up (product r 0.442, shadow r 0.48, centre within 2%)
RECIPE_CODE = {CUSHION: (
    "K = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)); T = lambda rgb: studio.texture_mask(rgb, 0.45, 4, 15)\n"
    "def smooth(rgb):\n"
    "    L = studio.lab(rgb)[..., 0]; hp = L - cv2.GaussianBlur(L, (0, 0), 1.5); tex = np.sqrt(cv2.GaussianBlur(hp ** 2, (0, 0), 2))\n"
    "    return (tex < 0.5) & (studio.shadow_like(rgb, texture=False) > 0.5)\n"
    "core = lambda rgb: cv2.erode(T(rgb).astype(np.uint8), K(31)).astype(bool)\n"
    "clip = lambda rgb: cv2.dilate(T(rgb).astype(np.uint8), K(19)).astype(bool) & ~(smooth(rgb) & ~core(rgb))\n"
    "KW = dict(protect=core, clip=clip, fill=0.68, offset=(-0.019, -0.016))\n")}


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
    re = r.get('raw_edge')
    if re and re['dL_max'] > RAW_EDGE_MAX: bad.append(f'raw edge dL {re["dL_max"]}')
    return bad


def fixes():
    out = {}
    for f in os.listdir(f'{P38}/tools'):
        if f.startswith('fx-') and f.endswith('.json'):
            d = json.load(open(f'{P38}/tools/{f}')); out[d['stem']] = d
    return out


def one(src):
    stem = os.path.basename(src)[:-4]
    slot = stem.split('-studio-still-')[1].rsplit('-', 1)[0]
    kind = 'pendant' if 'pendant' in slot else 'flat'
    # a retake can share its file name with a MOCK37 still (another folder): its own work file, and its own webp name
    ostem = stem + ('-rt' if '/fb122-stills-retakes-' in src and stem in COLLIDE else '')
    out = f'{ST}/out/{ostem}.png'
    fx = fixes().get(stem)
    code = ("import sys, json, cv2; sys.path.insert(0, %r); import studio, numpy as np; from PIL import Image\nKW = {}\n%s%s"
            "r, mo = studio.from_raw(%r, %r, %r, **KW); Image.fromarray((mo*255).astype(np.uint8)).save(%r); "
            "json.dump(r, open(%r, 'w'), indent=1)") % (f'{TOOLS}/stills', RECIPE_CODE.get(stem, ''), "KW['fade'] = 0\n" if fx else '', f'{REPO}/{src}', out, kind, out.replace('.png', '-mask.png'), out.replace('.png', '.post.json'))
    p = subprocess.run(['python3.12', '-I', '-B', '-c', code], capture_output=True, text=True)
    if p.returncode: return src, {'ok': False, 'why': 'studio.py: ' + p.stderr.strip().splitlines()[-1][:160]}
    post = json.load(open(out.replace('.png', '.post.json')))
    replay = None
    if fx:   # the MOCK38 colourfix2, replayed to its recorded targets on the same un-faded post and the same mask as MOCK38
        # (the product's colour comes out as MOCK38's; the SKU photo is not needed), and only then the border fade
        json.dump({}, open(out.replace('.png', '.json'), 'w'))
        cp = out.replace('.png', '-core.png')   # the product core before the fix: the fix also tints the shadow in the mask
        subprocess.run(['python3.12', '-I', '-B', '-c', (
            "import sys; sys.path.insert(0, %r); import studio, numpy as np; from PIL import Image; "
            "o = studio.load(%r); m = np.asarray(Image.open(%r)) > 127; f = np.asarray(Image.open(%r)).astype(np.float32) / 255; "
            "c, _ = studio.product_core(o, m, frame=f); Image.fromarray((c * 255).astype(np.uint8)).save(%r)") % (
            f'{TOOLS}/stills', out, out.replace('.png', '-mask.png'), out.replace('.png', '-frame.png'), cp)], check=True, capture_output=True)
        for h in fx['history'][1:]:
            t = h['target']
            subprocess.run(['python3.12', '-I', '-B', f'{TOOLS}/wheel/colourfix2.py', out, f'{t[0]:.1f}', f'{t[1]:.1f}', f'{t[2]:.1f}',
                            f'MOCK39 replay of MOCK38 colourfix2 ({fx["sku"]}), before the border fade'], check=True, capture_output=True, env=os.environ)
        replay = dict(targets=[h['target'] for h in fx['history'][1:]], on='the post mask, before the fade (as MOCK38); the fade then uses the product core found before the fix', colour_fix=json.load(open(out.replace('.png', '.json'))).get('colour_fix'))
        fp = out.replace('.png', '.fade.json')
        subprocess.run(['python3.12', '-I', '-B', '-c', (
            "import sys, json; sys.path.insert(0, %r); import studio, numpy as np; from PIL import Image; "
            "o = studio.load(%r); m = np.asarray(Image.open(%r)) > 127; f = np.asarray(Image.open(%r)).astype(np.float32) / 255; "
            "c = np.asarray(Image.open(%r)) > 127; "
            "b = dict(studio.raw_edge(o, f, m), **studio.backdrop_edge(o, m)); o2, rec = studio.border_fade(o, f, m, 96, core=c); studio.save(%r, o2); "
            "json.dump(dict(border_before=b, border_fade=rec), open(%r, 'w'))") % (
            f'{TOOLS}/stills', out, out.replace('.png', '-mask.png'), out.replace('.png', '-frame.png'), cp, out, fp)], check=True, capture_output=True)
        post.update(json.load(open(fp)))
    c = subprocess.run(['python3.12', '-I', '-B', f'{TOOLS}/stills/check2.py', ostem, out, 'all'], capture_output=True, text=True, env=os.environ)
    if c.returncode: return src, {'ok': False, 'why': 'check2.py: ' + c.stderr.strip().splitlines()[-1][:160]}
    r = json.loads(c.stdout.strip().splitlines()[-1])
    bad = gate(r, slot)
    keys = ('backdrop_lab', 'halo_by_side', 'product_rmax', 'shadow_rmax_p999', 'fill', 'centre', 'raw_edge', 'backdrop_edge')
    return src, {'ok': not bad, 'why': '; '.join(bad), 'check': {k: r[k] for k in keys}, 'out': out, 'slot': slot, 'recipe': stem in RECIPE_CODE,
                 'fade': post.get('border_fade'), 'edge_before': post.get('border_before'), 'colour_replay': replay}


def jobs():
    """{ QA id: (set, src) }: every published still, the MOCK38 shadow-r failures and the sconces pair"""
    j = {}
    for k, v in json.load(open(f'{P37}/index.json'))['items'].items():
        if v['ok']: j[k] = ('mock37', v['raw'])
    for k, v in json.load(open(f'{P38}/index.json'))['items'].items():
        if k in j: continue      # an id MOCK37 published stays MOCK37's (a retake never replaces it)
        if v['ok'] or 'shadow r' in v.get('why', '') or k == SCONCES: j[k] = ('mock38', v['src'])
    return j


J = jobs()
_names = [os.path.basename(s)[:-4] for s in {s for _, s in J.values()}]
COLLIDE = {n for n in _names if _names.count(n) > 1}

if __name__ == '__main__':
    os.makedirs(f'{ST}/out', exist_ok=True)
    srcs = sorted({s for _, s in J.values()})
    only = sys.argv[3].split(',') if len(sys.argv) > 3 else None      # re-run these stems, merged into the result
    prev = json.load(open(sys.argv[1]))['results'] if only and os.path.exists(sys.argv[1]) else {}
    if only: srcs = [s for s in srcs if os.path.basename(s)[:-4] in only]
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 6) as ex:
        res = dict(prev, **dict(ex.map(one, srcs)))
    json.dump(dict(jobs=J, results=res), open(sys.argv[1], 'w'), indent=1)
    print(len(J), 'ids,', len(srcs), 'raws;', sum(v['ok'] for v in res.values()), 'clear check2')
