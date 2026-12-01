"""publish2.py <room>: the room's spec items that have a final (out/<room>__<slot>.png) go into the repo: <room>/<slot>/<card>.png (1024)
+ .webp (512), a prompt record, and the manifest entry (round 1's schema). The manifest is re-read right before writing; an entry another
agent made is never replaced (only this batch's: post.round starting 'stills'). No supplier pixel is written: every still is generated.
The repo copy (2026-12-01) adds the gate: a still goes in only when pixcheck.py says 'no copy' against the card's supplier photos in
the scratch; the round's settings come from the spec (date, round, brief, plan, prompts_dir, jobs, style; an item's "type": "t2i"); and
every still gets its two rows in assets/manifest.json."""
import json, os, sys, glob
from PIL import Image
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import REPO, ST  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
room = sys.argv[1]; spec = json.load(open(f'{ST}/spec/{room}.json'))
BACK = ("Shot on a seamless warm off-white paper backdrop that sweeps from wall to floor in one even very light warm off-white tone (about #F0E7DB, neither yellow nor grey), "
        "no horizon line, no texture, evenly lit everywhere with no bright glow or halo around the product. One large soft key light from the upper left with gentle fill; a soft, gentle contact shadow under "
        "the product, falling slightly to the lower right. ")
CAM = {'A': ("Camera: a three-quarter view from the front-left, the lens about 30 degrees above the floor plane looking down at the product at an angle, not a top-down flat lay, so the front, the thickness and the sides of the "
             "product and the backdrop sweep behind it are visible; the product centred and filling about 80 percent of the square frame, the whole product in frame with clear empty backdrop margins on all sides, nothing cropped or hidden. "),
       'B': ("Camera: a long lens at the height of the boards' centres, looking straight at them, vertical lines straight; the pair centred and filling about 80 percent of the square frame's height, the whole pair in frame "
             "with clear empty backdrop margins on all sides, nothing cropped or hidden. ")}
TAIL = ("Premium interior catalogue product photograph, photorealistic, crisp true-to-life texture, accurate colours, neutral white balance. No props, no plants, no flowers, no furniture, no people, no text, no logos. "
        "Only the product, exactly as sold and as in the reference photos, and nothing else in the frame. The whole product is visible and nothing stands in front of it. "
        "The backdrop keeps one even tone right up to the product's edge: no glow, no light spill, no lighter or darker ring around the product, no rim light.")
CAM.update(spec.get('cams', {}))
# the round's settings come from the spec (the FB29 batch's are the defaults); an item with "type": "t2i" is a text-only render
DATE = spec.get('date', '2026-12-01'); ROUND = spec.get('round', 'stills ' + DATE); STYLE = spec.get('style', 'warm-modern')
BRIEF = spec.get('brief', 'briefs/wm-studio-stills-batch-2026-11-28.md'); PLAN = spec.get('plan', 'docs/proposals/wm-studio-stills-all-2026-11-28.md')
PDIR = spec.get('prompts_dir', 'assets/prompts/wm-stills-2026-11-28'); JOBS = spec.get('jobs', PDIR + '/jobs.json')
HERE = os.path.dirname(os.path.abspath(__file__))


def pixcheck(png, card, alpha):
    """the gate (studio-stills 4): pixcheck.py against every supplier photo of the card in the scratch; nothing is published without it"""
    import subprocess
    r = subprocess.run(['python3.12', '-I', '-B', os.path.join(HERE, 'pixcheck.py'), png, card, *([alpha] if os.path.exists(alpha) else [])], capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except Exception:  # noqa
        return dict(verdict='error', err=r.stderr[-300:])


rd = lambda f: json.load(open(f)) if os.path.exists(f) else None
entries = []
models = {}
for it in spec['items']:
    s = it['slot']; stem = f'{room}__{s}'; src = f'{ST}/out/{stem}.png'
    if it.get('skip') or not os.path.exists(src): continue
    pc = pixcheck(src, it['card'], f'{ST}/out/{stem}-alpha.png')
    if pc.get('verdict') != 'no copy' or not pc.get('photos'):
        print('NOT PUBLISHED (pixcheck: a copy, or no supplier photos in the scratch to check against)', stem, json.dumps(pc)[:300]); continue
    folder = it.get('folder', s)
    card_path = glob.glob(f"{REPO}/data/products/**/{it['card']}.json", recursive=True)[0].replace(REPO + '/', '')
    png = f"{REPO}/assets/renders/wheel-studio/{STYLE}/{room}/{folder}/{it.get('variant', it['card'])}.png"; os.makedirs(os.path.dirname(png), exist_ok=True)
    im = Image.open(src).convert('RGB'); assert im.size == (1024, 1024)
    im.save(png, optimize=True); im.resize((512, 512), Image.LANCZOS).save(png[:-4] + '.webp', quality=90, method=6)
    post = rd(f'{ST}/out/{stem}.json') or {}
    for x in ('fix', 'defringe', 'flatten'):
        r = rd(f'{ST}/out/{stem}-{x}.json')
        if r: post[x] = r
    post.update(round=ROUND, supplier_pixel_check=dict(tool='pixcheck.py: SIFT + similarity RANSAC, high-frequency NCC, against every supplier photo', result=pc), fb29='no halo: backdrop darker-only (round 1 studio.py from_matte), edge un-mixed with the background-removal matte; the cool un-mix fringe clamped; the non-shadow sides flat')
    ck = rd(f'{ST}/out/{stem}-check.json')
    check = dict(render_lab=ck['render_lab'], sku_lab=ck['sku_lab'], de00=ck['de00'], de00_exposure_matched=ck['de00_exposure_matched'], exposure_k=ck['exposure_k'],
                 reference=('card dominant_hex ' + it['sel'][4:]) if it.get('sel', '').startswith('hex:') else 'the SKU photo',
                 spec_2_1=dict(backdrop_lab=ck['backdrop_lab'], halo_by_side=ck['halo_by_side'], ring_px_lighter_1L=ck['ring_px_lighter_1L'], edge_10_90_px=ck['edge_10_90_px'],
                               product_rmax=ck['product_rmax'], shadow_rmax=ck['shadow_rmax_p999'], fill=ck['fill'], centre=ck['centre']))
    rec_rel = f"{PDIR}/studio-{it.get('variant', it['card'])}.json"
    prods = it.get('products') or [dict(sku=it.get('sku'), option=it.get('option', {}), role=it.get('role'))]
    e = dict(variant=it.get('variant', it['card']), room=room, slot=it.get('manifest_slot', s), default=True, products=[dict(card_id=it['card'], card=card_path, **p) for p in prods],
             png=png.replace(REPO + '/', ''), webp=png.replace(REPO + '/', '')[:-4] + '.webp', prompt_record=rec_rel, check=check, post=post)
    if it.get('note'): e['note'] = it['note']
    if it.get('shared_with'): e['shared_with'] = it['shared_with']
    entries.append(e)
    prompt = it.get('prompt_full') or (it['text'] if it.get('angle') == 'W' else it['text'] + BACK + CAM[it.get('angle', 'A')] + TAIL)
    res = '2K' if it['model'] == 'nano-banana-2' and it.get('res') == '2K' else '1K'
    t2i = it.get('type') == 't2i'
    job = dict(model=f"{it['model']} {res} {'t2i' if t2i else 'i2i'}", tokens=it.get('tokens'), pid=it.get('pid'), share=f"https://www.var2.ai/image/{it.get('pid')}", input='none (text only)' if t2i else ' + '.join(it['ref']) + ' (references only)',
               idempotency_key=it.get('key'), matte=dict(model='remove-background', tokens=50, pid=it.get('matte_pid')), earlier=it.get('earlier', []))
    models[e['variant']] = job['model'] + ' + remove-background + code'
    rec = dict(asset_id=f"wm-wheel-studio-{it['card']}", variant=it['card'], date=DATE, brief=BRIEF,
               plan=PLAN, jobs=[job], prompt=prompt, seed='not seedable (flux-2 / nano-banana-2)', settings=dict(aspect_ratio='1:1', resolution=res, **({'type': 'text-to-image'} if t2i else {})),
               post='stills tools (scratch): studio.py from_matte (balance on the backdrop to L* 92 / a* 1 / b* 7, backdrop rebuilt darker-only, edge un-mixed with the matte, reframed), fix.py (colour toward the SKU, when dE00 > 3.5), defringe.py, flatten.py; check2.py for 2.1',
               references=('none as image input: the SKU photos were read by eye to write the description; no supplier pixel in the still' if t2i else
                           'the card SKU photos by their supplier URLs, as references only; no supplier pixel in the still'), supplier_pixel_check=pc)
    if it.get('note'): rec['note'] = it['note']
    json.dump(rec, open(f'{REPO}/{rec_rel}', 'w'), indent=1, ensure_ascii=False)
MF = f'{REPO}/assets/renders/wheel-studio/{STYLE}/manifest.json'
m = json.load(open(MF)); idx = {v['variant']: i for i, v in enumerate(m['variants'])}
added, replaced, kept = [], [], []
for e in entries:
    if e['variant'] in idx:
        old = m['variants'][idx[e['variant']]]
        if str((old.get('post') or {}).get('round', '')).startswith('stills'):
            m['variants'][idx[e['variant']]] = e; replaced.append(e['variant'])
        else:
            kept.append(e['variant'])
    else:
        m['variants'].append(e); added.append(e['variant'])
tot = json.load(open(f'{REPO}/{JOBS}'))['tokens_total']
m.setdefault('rounds', []).append(dict(round=ROUND, room=room, brief=BRIEF, plan=PLAN,
                                       added=added, replaced=replaced, tokens_total_so_far=tot, ledger=JOBS, status="not QA'd; HD_PUBLIC=0 only"))
tmp = MF + '.tmp'; json.dump(m, open(tmp, 'w'), indent=1, ensure_ascii=False); os.replace(tmp, MF)
# assets/manifest.json: two rows per still (the 1024 png and the 512 webp), as the FB29 stills were registered on 2026-12-01; a row with the
# same id is replaced (a re-shoot), so the file keeps one row per file
import hashlib
AMF = f'{REPO}/assets/manifest.json'; A = json.load(open(AMF)); at = {a.get('id'): n for n, a in enumerate(A['assets'])}
for e in entries:
    for ext, kind, sfx in (('png', '1024 png', ''), ('webp', '512 webp', '-webp')):
        p = e[ext]; f = f'{REPO}/{p}'
        row = dict(id=f"wm-wheel-studio-{room}-{e['variant']}{sfx}", path=p, kind=f'wheel studio still (FB29) {kind}', room=room, style=STYLE, created=DATE,
                   model=models[e['variant']], recipe=f'assets/renders/wheel-studio/{STYLE}/manifest.json', tokens=0, status="not QA'd; HD_PUBLIC=0 only (rule 7)",
                   prompts=e['prompt_record'], sha256=hashlib.sha256(open(f, 'rb').read()).hexdigest(), bytes=os.path.getsize(f))
        if row['id'] in at:
            A['assets'][at[row['id']]] = row
        else:
            at[row['id']] = len(A['assets']); A['assets'].append(row)
tmp = AMF + '.tmp'; open(tmp, 'w').write(json.dumps(A, indent=1, ensure_ascii=False)); os.replace(tmp, AMF)
print('added', len(added), 'replaced', replaced, 'kept (another agent\'s)', kept, 'variants', len(m['variants']))
