"""MOCK40: the studio post (studio.from_raw with the MOCK39 border fade, then check2.py spec 2.1 with the MOCK39 gate and raw_edge
<= 1.0) on
  fb123   the FB123 stills QA passed (qa/qa-fb123-stills-2026-12-19.json), read-only from the session scratch the raws were
          made in (FB123_RAWS/<src_path>; not merged on this branch), and boho-hall/basket-3 (QA borderline colour) with a
          colourfix2 toward the card's dominant #B5A68C, measured exposure-matched (check2 sel hex:)
  remask  the stills on the site whose matte tore (MOCK39's list), from their raws in the repo, with a code-mask recipe
          (tools/recipes.py), and the two Mediterranean kitchen bench pads (recipe pad: the border fade spares the pad's end)
  HD_SCRATCH=<scratch> FB123_RAWS=<dir> python3.12 -I -B post.py <result.json> [workers] [only,stems]"""
import json, os, sys, subprocess
from concurrent.futures import ProcessPoolExecutor
REPO = '/home/user/homedesign-app'
TOOLS = f'{REPO}/assets/renders/tools'
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.join(os.environ['HD_SCRATCH'], 'stills')
RAWS = os.environ.get('FB123_RAWS', '')
QA = f'{REPO}/qa/qa-fb123-stills-2026-12-19.json'
FADE = f'{REPO}/assets/renders/fb122-post-fade-2026-12-19/index.json'
LAMP = ('pendant', 'sconce', 'lamp', 'light')
RAW_EDGE_MAX = 1.0
BASKET = 'R-boho-hall-studio-still-basket-3'
BASKET_HEX = '#B5A68C'       # the card's dominant_hex (QA: the SKU jute is grey-taupe; the prompt hex #B59A72 was warmer)
COLOUR_FIX_MAX = 3.5
# MOCK40 item 2 / 3: the torn mattes on the site and the bench pads, by QA id: the recipe (tools/recipes.py); '+rim' adds
# recipes.rim_clamp after the post (the light rim the code mask leaves round a cream product). The ones the eye still rejects
# (tools/eye.json) go off the site
REMASK = {
    'R-mediterranean-master-studio-still-throw-1': 'texclip+rim',
    'R-modern-country-master-studio-still-sill-vase-2': 'lit+rim',
    'R-modern-country-work-studio-still-desk-candle-1': 'lit',
    'R-nordic-boy-studio-still-wall-sconce-2': 'lit',
    'R-nordic-master-studio-still-pillowcases-2': 'lit',
    'R-nordic-master-studio-still-pillowcases-3': 'lit+rim',
    'R-modern-country-master-studio-still-bedside-sconces-3': 'texclip',
    'R-modern-country-master-studio-still-floor-lamp-5': 'lit+rim',
    'R-nordic-master-studio-still-cushions-5': 'lit+rim',
    'R-nordic-boy-studio-still-pillowcase-2': 'lit',
    'R-boho-kitchen-studio-still-kitchen-sconce-1': 'texclip+rim',
    'R-modern-country-bath-studio-still-towel-ring-1': 'ring',
    'R-mediterranean-kitchen-studio-still-bench-pad-1': 'pad',
    'R-mediterranean-kitchen-studio-still-bench-pad-2': 'pad+rim',
}


# MOCK40: FB123 stills whose default code mask tore at the eye (a cream or lit product on the cream): posted again with a recipe
FB123_RECIPE = json.load(open(os.path.join(HERE, 'fb123-recipes.json'))) if os.path.exists(os.path.join(HERE, 'fb123-recipes.json')) else {}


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
    if not re or re['dL_max'] > RAW_EDGE_MAX: bad.append(f'raw edge dL {re["dL_max"] if re else "not measured"}')
    return bad


def check2(stem, out, sel='all'):
    c = subprocess.run(['python3.12', '-I', '-B', f'{TOOLS}/stills/check2.py', stem, out, sel], capture_output=True, text=True, env=os.environ)
    if c.returncode: raise RuntimeError('check2.py: ' + c.stderr.strip().splitlines()[-1][:160])
    return json.loads(c.stdout.strip().splitlines()[-1])


def py(code):
    p = subprocess.run(['python3.12', '-I', '-B', '-c', code], capture_output=True, text=True)
    if p.returncode: raise RuntimeError(p.stderr.strip().splitlines()[-1][:200])


def one(job):
    qid, src, recipe = job[:3]
    fill = job[3] if len(job) > 3 else None
    stem = qid
    slot = stem.split('-studio-still-')[1].rsplit('-', 1)[0]
    kind = 'pendant' if 'pendant' in slot else 'flat'
    out = f'{ST}/out/{stem}.png'
    fixit = qid == BASKET
    try:
        code = ("import sys, json; sys.path.insert(0, %r); sys.path.insert(0, %r); import studio, recipes, numpy as np; from PIL import Image\n"
                "KW = recipes.kw(%r) if %r else {}\n%s%s"
                "r, mo = studio.from_raw(%r, %r, %r, **KW); Image.fromarray((mo*255).astype(np.uint8)).save(%r)\n"
                "if %r: o2, r['rim_clamp'] = recipes.rim_clamp(studio.load(%r), mo); studio.save(%r, o2)\n"
                "json.dump(r, open(%r, 'w'), indent=1)") % (f'{TOOLS}/stills', HERE, recipe.split('+')[0], recipe, "KW['fade'] = 0\n" if fixit else '', f"KW['fill'] = {fill}\n" if fill else '',
                                                           src, out, kind, out.replace('.png', '-mask.png'), recipe.endswith('+rim'), out, out, out.replace('.png', '.post.json'))
        py(code)
        post = json.load(open(out.replace('.png', '.post.json')))
        cfix = None
        if fixit:   # colourfix2 toward the card hex, exposure-matched (as MOCK38's fix.py), on the un-faded post; then the fade
            json.dump({}, open(out.replace('.png', '.json'), 'w'))
            cp = out.replace('.png', '-core.png')
            py(("import sys; sys.path.insert(0, %r); import studio, numpy as np; from PIL import Image; "
                "o = studio.load(%r); m = np.asarray(Image.open(%r)) > 127; f = np.asarray(Image.open(%r)).astype(np.float32) / 255; "
                "c, _ = studio.product_core(o, m, frame=f); Image.fromarray((c * 255).astype(np.uint8)).save(%r)") % (
                f'{TOOLS}/stills', out, out.replace('.png', '-mask.png'), out.replace('.png', '-frame.png'), cp))
            import numpy as np, cv2
            to_lin = lambda s: np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4)
            to_srgb = lambda l: np.where(np.clip(l, 0, None) <= 0.0031308, l * 12.92, 1.055 * np.clip(l, 0, None) ** (1 / 2.4) - 0.055)
            sel = f'hex:{BASKET_HEX}'
            r0 = check2(stem, out, sel)
            hist = [dict(step=0, render=r0['render_lab'], target_hex=BASKET_HEX, de00=r0['de00'], de00_exp=r0['de00_exposure_matched'])]
            for i in range(3):
                r = check2(stem, out, sel)
                if i and r['de00_exposure_matched'] <= 1.5: break
                ls = to_lin(cv2.cvtColor(np.float32(r['sku_lab'])[None, None], cv2.COLOR_Lab2RGB)[0, 0])
                lo = to_lin(cv2.cvtColor(np.float32(r['render_lab'])[None, None], cv2.COLOR_Lab2RGB)[0, 0])
                k = float(lo @ [0.2126, 0.7152, 0.0722]) / float(ls @ [0.2126, 0.7152, 0.0722])
                t = cv2.cvtColor(np.float32(np.clip(to_srgb(ls * k), 0, 1))[None, None], cv2.COLOR_RGB2Lab)[0, 0]
                subprocess.run(['python3.12', '-I', '-B', f'{TOOLS}/wheel/colourfix2.py', out, f'{t[0]:.1f}', f'{t[1]:.1f}', f'{t[2]:.1f}',
                                f'MOCK40: QA borderline colour, toward the card dominant {BASKET_HEX}, exposure-matched'], check=True, capture_output=True, env=os.environ)
                r = check2(stem, out, sel)
                hist.append(dict(step=i + 1, target=[round(float(x), 1) for x in t], render=r['render_lab'], de00=r['de00'], de00_exp=r['de00_exposure_matched']))
            fp = out.replace('.png', '.fade.json')
            py(("import sys, json; sys.path.insert(0, %r); import studio, numpy as np; from PIL import Image; "
                "o = studio.load(%r); m = np.asarray(Image.open(%r)) > 127; f = np.asarray(Image.open(%r)).astype(np.float32) / 255; "
                "c = np.asarray(Image.open(%r)) > 127; "
                "b = dict(studio.raw_edge(o, f, m), **studio.backdrop_edge(o, m)); o2, rec = studio.border_fade(o, f, m, 96, core=c); studio.save(%r, o2); "
                "json.dump(dict(border_before=b, border_fade=rec), open(%r, 'w'))") % (
                f'{TOOLS}/stills', out, out.replace('.png', '-mask.png'), out.replace('.png', '-frame.png'), cp, out, fp))
            post.update(json.load(open(fp)))
            rf = check2(stem, out, sel)
            cf = json.load(open(out.replace('.png', '.json'))).get('colour_fix') or {}
            cfix = dict(tool='assets/renders/tools/wheel/colourfix2.py', fix=cf.get('fix'), target=f'card dominant_hex {BASKET_HEX}', sku_photo=f'none: the card hex {BASKET_HEX} (check2 sel hex:)',
                        de00_before=hist[0]['de00_exp'], de00_after=rf['de00_exposure_matched'], de00_raw_after=rf['de00'], history=hist,
                        measure='check2.py exposure-matched dE00 vs the card hex, after the border fade')
        r = check2(stem, out)
    except Exception as e:  # noqa: BLE001
        return qid, {'ok': False, 'why': str(e)[:200], 'src': src}
    bad = gate(r, slot)
    if cfix and cfix['de00_after'] > COLOUR_FIX_MAX: bad.append(f"colour: dE00 {cfix['de00_after']} > {COLOUR_FIX_MAX} after colourfix2")
    keys = ('backdrop_lab', 'halo_by_side', 'product_rmax', 'shadow_rmax_p999', 'fill', 'centre', 'raw_edge', 'backdrop_edge')
    return qid, {'ok': not bad, 'why': '; '.join(bad), 'check': {k: r[k] for k in keys}, 'out': out, 'slot': slot, 'src': src, 'recipe': recipe or None, 'fill': fill or 0.72,
                 'fade': post.get('border_fade'), 'rim_clamp': post.get('rim_clamp'), 'edge_before': post.get('border_before'), **({'colour_fix': cfix} if cfix else {})}


def jobs():
    j = {}
    qa = json.load(open(QA))
    for k, v in qa.items():
        if str(v.get('verdict', '')).startswith('pass') or k == BASKET:
            j[k] = ('fb123', os.path.join(RAWS, v['src_path']), FB123_RECIPE.get(k, ''))
    fade = json.load(open(FADE))['items']
    for k, rcp in REMASK.items():
        j[k] = ('remask', f"{REPO}/{fade[k]['src']}", rcp)
    return j


if __name__ == '__main__':
    os.makedirs(f'{ST}/out', exist_ok=True)
    J = jobs()
    only = sys.argv[3].split(',') if len(sys.argv) > 3 else None
    prev = json.load(open(sys.argv[1]))['results'] if only and os.path.exists(sys.argv[1]) else {}
    todo = [(k, s, r) for k, (_, s, r) in sorted(J.items()) if not only or k in only]
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 6) as ex:
        res = dict(prev, **dict(ex.map(one, todo)))
        # spec 2.1's fill runs 0.68-0.76: a square or round product whose corners or shadow leave the circle at the default 0.72
        # is framed again at 0.68 (MOCK39's tassel cushion); only a still that failed on the circle alone
        circle = lambda w: w and all(p.startswith(('product r', 'shadow r')) for p in w.split('; '))
        again = [(k, s, r, 0.68) for k, s, r in todo if not res[k]['ok'] and circle(res[k]['why'])]
        for k, v in ex.map(one, again):
            v['first'] = dict(fill=0.72, why=res[k]['why']); res[k] = v
    json.dump(dict(jobs={k: list(v) for k, v in J.items()}, results=res), open(sys.argv[1], 'w'), indent=1)
    print(len(J), 'ids;', len(again), 'framed at 0.68;', sum(v['ok'] for v in res.values()), 'clear check2')
