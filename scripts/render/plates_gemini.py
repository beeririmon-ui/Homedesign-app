"""plates_gemini.py: FB119 empty-room plates on Gemini (nano-banana-2) for the frames Seedream does not reach
(owner FB121/FB122, 2026-12-18: "המשך בשניהם עד סיום הקרדיט").

usage: HD_SCRATCH=... python3 scripts/render/plates_gemini.py --room hall [--ids id,id] --cap-usd 79 --out <review dir> [--tag t0]
Prompt = the plate rules + the FB118 spec of the style/room (docs/proposals/fb118-room-architecture-2026-12-18.json:
window, ceiling, floor, walls, door, fixed furniture, prompt_keywords, wow, light, negative + negative_common)
+ the frame-fraction coordinates of the clay lines (clay_lines.py). Image 1 = the FB119 clay guide-plate only.
Gate: masks.camfit with the clay ids (advisory) + an overlay sheet for the eye check. Spend is logged in
status/render-ledger.json (gemini_run.Ledger), and the run stops before a call that would pass --cap-usd.

--prep (FB123, the var2 method that held the camera on close frames, B1/B2 2026-11-17/19): image 1 = the PREPARED plate
(prep_plate_fb119.py: the clay recoloured with the FB119 materials and shaded, the clay's exact geometry) as THE image to
edit, image 2 = an accepted FB119 plate of the same style (materials, light and black point only; REF_PLATE or --ref);
the raw result then goes through compose_plate_fb119.py (clay-relative relight L* only, plaster a*/b*, the grade fitted to
image 2). --adhoc takes clay_fb101 ad-hoc job files (e.g. the FB120 kitchens that have no registry job) and makes their
plate jobs (output = the clay dir's parent / plate.png). --max-usd stops the run at a total in the --ledger file alone.
"""
import argparse, json, os, re, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gemini_run as g, masks, clay_lines as LN  # noqa: E402
import compose_plate_fb119 as CP  # noqa: E402

ARCH = 'docs/proposals/fb118-room-architecture-2026-12-18.json'
ROOM_KEY = {'hall': 'entry'}
HEAD = ("Image 1 IS the camera and the geometry of the room, a flat clay render from the exact camera we need. "
        "Make it a photoreal interior photograph by re-surfacing every plane with the real materials below. "
        "Keep its position, lens, horizon and framing exactly: do not widen, crop, zoom, tilt, move back or recompose; "
        "if the view is close or cropped, keep it so. Every door, opening and window stays exactly where image 1 has it, with the same size; a wall stays a wall. Every line stays where image 1 draws it "
        "(x, y = fractions of the frame from the top-left):\n")
HEAD_PREP = ("Image 1 IS the photograph to edit: a prepared render of this exact room from the exact camera we need, already "
             "carrying its materials and tones. Make it a photoreal interior photograph by refining every surface into the real "
             "material below, with natural daylight, soft shadows and fine detail. Keep its position, lens, horizon and framing "
             "exactly: do not widen, crop, zoom, tilt, move back or recompose; image 1 is a close view and stays close. Every plane, "
             "edge, door, opening, window and piece of furniture stays exactly where image 1 has it, with the same size; a wall stays "
             "a wall. Image 2 is another room of the same house, already approved: take from it only the finish of the materials, the "
             "quality and colour of the light and the black point; do not copy its camera, layout, window, furniture or objects. "
             "Every line stays where image 1 draws it (x, y = fractions of the frame from the top-left):\n")
FB119 = 'assets/renders/fb119-rooms-2026-12-18/'
REF_PLATE = {   # one accepted FB119 plate per style (index.json result 'pass'); our renders, no supplier image
    'nordic': FB119 + 'master/plate-nordic-master-MB1.jpg', 'boho': FB119 + 'master/plate-boho-master-MB1.jpg',
    'mediterranean': FB119 + 'master/plate-mediterranean-master-MB1.jpg', 'japandi': FB119 + 'master/plate-japandi-master-MB1.jpg',
    'modern-country': FB119 + 'kitchen/plate-modern-country-kitchen-D1.jpg'}
TAIL = ("\nEmpty room: architecture and fixed furniture only. No product of any kind and no props: no rug, runner, mat, "
        "curtain, blind, lamp, table lamp, wall light, sconce, picture light, coat hooks, wall hooks, peg rail items, art, mirror, plant, vase, basket, tray, book, cushion, throw or objects; every "
        "shelf, niche, sill and surface empty. No lamp is lit. 24 mm, level camera, straight verticals. Editorial interior "
        "photograph, photoreal. No people, no text, no watermark, no extra window or door.")


PRODUCT_WORDS = re.compile(r'lantern|pendant|lamp|sconce|curtain|blind|rug|vase|plant|cushion|throw|basket|tray|candle|art\b|print|picture light|hook', re.I)
# FB125 (2026-12-19): + 'picture light' and 'hook' (modern-country entry light line "brass picture lights over the corridor gallery"
# brought brass lights and hooks into H0/C0)


CEIL_WORDS = re.compile(r'ceiling|beam|\blog\b|vault|rose|hari', re.I)


def _strip(t, more=None):
    """drop the ';' clauses that name a product (the spec's wow and light lines name the lamps of the lit frame), and with
    more= also those that match it (the ceiling, when the clay shows none)"""
    return '; '.join(c for c in re.split(r';\s*', t) if not PRODUCT_WORDS.search(c) and not (more and more.search(c)))


def ceiling_seen(clay_dir, frame, min_px=4000):
    """does the clay show any ceiling (flat, vault or beams)? A close frame often does not, and the spec's ceiling text then
    only invites the model to pull back and show it"""
    ids = cv2.imread(f'{clay_dir}/ids-{frame}.png', cv2.IMREAD_UNCHANGED)
    ids = ids[..., 0] if ids.ndim == 3 else ids
    names = json.load(open(f'{clay_dir}/ids-{frame}.json'))
    v = [x for k, x in names.items() if k in ('shell-ceiling', 'shell-vault', 'shell-beam')]
    return bool(v) and int(np.isin(ids, v).sum()) >= min_px


NOT_IN_FRAME = {'D1': ('tall_units',), 'K-boy': ('chair',)}   # FB125: the K-boy clay draws no chair (bed and desk only)   # FB124 (master-designer fb119 review 2.3): the D1 clay draws only the lower run; the
# "tall units" line made the model put a tall column at the run end, on the floor-vase slot (D-HC5). Dropped like the products.


def spec_text(arch, style, room, strip=False, ceiling=True, frame=None):
    s = arch['styles'][style]['rooms'][ROOM_KEY.get(room, room)]
    w = s.get('window') or {}
    ff = s.get('fixed_furniture') or {}
    if isinstance(ff, dict) and frame in NOT_IN_FRAME:
        ff = {k: v for k, v in ff.items() if k not in NOT_IN_FRAME[frame]}
    ff = '; '.join(f'{k}: {v}' for k, v in ff.items()) if isinstance(ff, dict) else str(ff)
    ce = s.get('ceiling') or {}
    if strip:   # prep mode: the spec's product lines (pendants hung from the ceiling, a blind on the window) are not the plate's
        ce = dict(ce, details={k: v for k, v in (ce.get('details') or {}).items() if not PRODUCT_WORDS.search(k + ' ' + json.dumps(v))})
        w = dict(w, frame=_strip(str(w.get('frame', '')).replace(', ', '; '))) if w else w
    lt = s.get('light') or {}
    # FB123 (2026-12-19): in prep mode the light line is stripped too (boho W0: "through the French window's reed blind"
    # brought the blind back), the ceiling words leave the keywords when no ceiling is seen, and an empty signature is dropped
    # FB125: the wow is one sentence with commas (bath B2 "..., mirror and two sconces floating on the stone"), so in prep mode
    # it is split on commas too and only the product clause goes (as the blind and the lanterns), not the whole signature
    sig = (_strip(s.get('wow', '').replace(', ', '; '), None if ceiling else CEIL_WORDS).replace('; ', ', ') if strip else s.get('wow', '')).strip()
    neg = list(arch.get('negative_common') or []) + list(s.get('negative') or [])
    parts = [
        f"Window: {w.get('type', '')}; frame {w.get('frame', '')}." if w else '',
        (f"Ceiling: {ce.get('type', '')} (details {json.dumps(ce.get('details', {}), ensure_ascii=False)})." if ceiling else
         "The ceiling is above the top edge of the frame and is not visible; show no ceiling, cornice, rose, vault or beam.") if ce else '',
        f"Floor: {s.get('floor', '')}.", f"Walls: {s.get('walls', '')}.", (f"Doors: {s.get('door', '')}." if not strip else
                                                                          "Doors and openings: only where image 1 shows them; no other door or doorway."),
        f"Fixed furniture, part of the room, not sold: {ff}." if ff else '',
        'Character: ' + ', '.join(k for k in (s.get('prompt_keywords') or []) if not (strip and (PRODUCT_WORDS.search(k) or (not ceiling and CEIL_WORDS.search(k))))) + '.',
        sig and f"The signature of this room: {sig}.",
        f"Light: {lt.get('time', '')}; {_strip(lt.get('sun_dir', '')) if strip else lt.get('sun_dir', '')}." if lt else '',
        ('Avoid: ' + '; '.join(neg) + '.') if neg else '',
    ]
    return '\n'.join(p for p in parts if p)


def overlay(plate, clay, ids_png, ids_json, label):
    a = masks.to_canvas(masks.read(plate)).copy()
    b = masks.to_canvas(masks.read(clay))
    e = cv2.Canny(cv2.cvtColor(b, cv2.COLOR_BGR2GRAY), 20, 60) > 0
    ids = cv2.imread(ids_png, cv2.IMREAD_UNCHANGED)
    ids = ids[..., 0] if ids.ndim == 3 else ids
    sh = masks._shell_shell(ids, json.load(open(ids_json)))
    a[cv2.dilate((e & ~sh).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0] = (0, 220, 255)
    a[cv2.dilate((e & sh).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0] = (0, 0, 255)
    a = cv2.resize(a, (960, 540))
    bar = np.zeros((34, 960, 3), np.uint8)
    cv2.putText(bar, label, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (255, 255, 255), 2)
    return np.vstack([bar, a])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--room', required=True)
    ap.add_argument('--ids')
    ap.add_argument('--cap-usd', type=float, required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--tag', default='t0')
    ap.add_argument('--ledger', help='a separate ledger file (spend counted together with the main ledger for the cap)')
    ap.add_argument('--lens', default='24 mm', help='lens wording in the prompt, e.g. "35 mm full-frame equivalent"')
    ap.add_argument('--framing', default='', help='explicit framing text (house-plan frame_measured as % of the width)')
    ap.add_argument('--prep', action='store_true', help='image 1 = prep-plate.png, image 2 = the accepted same-style plate; compose after')
    ap.add_argument('--ref', help='image 2 override (with --prep)')
    ap.add_argument('--adhoc', help='comma-separated clay_fb101 ad-hoc job files (their plate jobs are made from them)')
    ap.add_argument('--wide', type=float, help='with --prep: send <clay>-wF/prep-plate.png (prep_plate_fb119.py --wide F) and crop back')
    ap.add_argument('--max-usd', type=float, help='stop before a call that would take the --ledger file alone past this')
    ap.add_argument('--lead', default='', help='a sentence put FIRST in the prompt, before the head (FB123: "No pendant, no lantern" on japandi D2)')
    a = ap.parse_args()
    os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    arch = json.load(open(ARCH))
    jobs = [json.loads(l.strip().rstrip(',')) for l in open('status/render-jobs.json') if l.startswith('{"id"')]
    want = set(a.ids.split(',')) if a.ids else None
    sel = [j for j in jobs if j['stage'] == 'plate' and j['room'] == a.room and (not want or j['id'] in want)]
    for f in (a.adhoc.split(',') if a.adhoc else []):
        cj = json.load(open(f))
        sel.append(dict(cj, id=cj['id'].replace('-clay', '-plate'), stage='plate',
                        output=os.path.dirname(cj['output'].rstrip('/')) + '/plate.png', adhoc=f))
    main_p = g.C.rp(g.CFG['ledger_file'])
    L = g.Ledger(os.path.abspath(a.ledger) if a.ledger else main_p)
    spent = (lambda: L.d['spent_usd'] + (json.load(open(main_p)).get('spent_usd', 0) if a.ledger else 0))
    os.makedirs(a.out, exist_ok=True)
    idx_p = os.path.join(a.out, 'index.json')
    idx = json.load(open(idx_p)) if os.path.exists(idx_p) else dict(room=a.room, lane='gemini nano-banana-2', frames={})
    model = g.CFG['models']['nano-banana-2']['id']
    pr = g.CFG['prices_usd'][model]
    est = round(pr['out']['2K'] + ((2240 if a.prep else 1120) + 1600) * pr['in_per_mtok'] / 1e6, 4)
    for j in sel:
        clay = os.path.dirname(g.expand(j['output'])) + '/clay'
        ids_png, ids_json = f"{clay}/ids-{j['frame']}.png", f"{clay}/ids-{j['frame']}.json"
        if not os.path.exists(f'{clay}/guide-plate.png'):
            print(j['id'], 'no clay'); continue
        if spent() + est > a.cap_usd:
            print('cap stop', spent()); break
        if a.max_usd is not None and L.d['spent_usd'] + est > a.max_usd:
            print('ledger stop', L.d['spent_usd']); break
        cin = f'{clay}-w{a.wide:g}' if a.wide else clay      # the clay the model sees (lines, image 1)
        if a.prep and not os.path.exists(f'{cin}/prep-plate.png'):
            print(j['id'], 'no prep-plate (run prep_plate_fb119.py)'); continue
        ref = a.ref or REF_PLATE.get(j['style'])
        tid = f"FB119{'P' if a.prep else 'G'}-{a.tag}-{j['id']}"
        prompt = ((a.lead.strip() + '\n' if a.lead.strip() else '') + (HEAD_PREP if a.prep else HEAD) + '\n'.join('- ' + x for x in LN.lines(cin, j['frame'])) + '\n' +
                  (a.framing + '\n' if a.framing else '') +
                  f"Empty {a.room} of the {j['style']} house, frame {j['frame']}.\n" + spec_text(arch, j['style'], a.room, strip=a.prep,
                                                                                                ceiling=not a.prep or ceiling_seen(cin, j['frame']),
                                                                                                frame=j['frame']) + TAIL.replace('24 mm', a.lens))
        imgs = [dict(type='image', mime_type='image/png', data=g._b64(f'{cin}/prep-plate.png' if a.prep else f'{clay}/guide-plate.png'))]
        if a.prep:
            imgs.append(dict(type='image', mime_type='image/jpeg', data=g._b64(ref)))
        payload = dict(model=model, input=[dict(type='text', text=prompt)] + imgs,
                       response_modalities=['image'], response_format=dict(type='image', aspect_ratio='16:9', image_size='2K'))
        L.set(tid, state='sending', model=model, cost_usd=est, attempts=1, started=g.now(),
              note='FB119 plate on Gemini (FB121/FB122)' + (f'; FB123 prep method, image 2 {ref}' if a.prep else ''))
        os.makedirs(os.path.join(a.out, 'prompts'), exist_ok=True)
        json.dump(dict(id=tid, job=j['id'], model=model, image_size='2K', aspect_ratio='16:9', lens=a.lens, framing=a.framing, lead=a.lead or None, wide=a.wide,
                       image1=f'{cin}/prep-plate.png' if a.prep else f'{clay}/guide-plate.png', image2=ref if a.prep else None,
                       prompt=prompt), open(os.path.join(a.out, 'prompts', f"{j['style']}-{j['frame']}-{a.tag}.json"), 'w'), indent=1, ensure_ascii=False)
        try:
            img, resp = g.call(model, payload)
        except Exception as e:  # noqa: BLE001
            msg = g._redact(str(e))[:200]
            L.set(tid, state='failed', note=msg, cost_usd=0)  # an HTTP error returns no image and is not billed
            print(tid, 'ERR', msg)
            if any(k in msg.lower() for k in ('401', '403', '429', 'quota', 'billing', 'exhausted')):
                break
            continue
        if not img:
            L.set(tid, state='failed-billed', note='no image'); continue
        o = os.path.join(os.path.dirname(g.expand(j['output'])), f"plate-fb119{'p' if a.prep else 'g'}-{a.tag}.png")
        open(o, 'wb').write(img)
        if a.wide:   # back to the 24 mm frame: the centre crop round the principal point
            im = cv2.imread(o)
            cam = json.load(open(f'{clay}/clay.json'))['camera']
            hh, ww = im.shape[:2]
            u0, v0, f_ = cam['u0'], cam['v0'], a.wide
            x0, x1 = (u0 - u0 / f_) * ww, (u0 + (1 - u0) / f_) * ww
            y0, y1 = (v0 - v0 / f_) * hh, (v0 + (1 - v0) / f_) * hh
            M_ = np.float32([[2720 / (x1 - x0), 0, -x0 * 2720 / (x1 - x0)], [0, 1530 / (y1 - y0), -y0 * 1530 / (y1 - y0)]])
            os.replace(o, o[:-4] + '-wide.png')
            cv2.imwrite(o, cv2.warpAffine(im, M_, (2720, 1530), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE))
        cf = masks.camfit(o, f'{clay}/guide-plate.png', ids_png=ids_png, ids_json=ids_json)
        comp = None
        if a.prep:   # the code post step; geometry unchanged, so camfit stays the raw's
            raw = o
            o = o[:-4] + '-c.png'
            comp = CP.compose(raw, clay, j['frame'], ref, o, o[:-4] + '.json')
        L.set(tid, state='generated', output=o, gates=dict(camfit=cf), finished=g.now())
        lab = f"{j['style']} {j['frame']} {a.tag} camfit {cf['median_px']}/{cf['p90_px']} ({cf.get('scope', '')[:5]}, advisory)"
        cv2.imwrite(os.path.join(a.out, f"ov-{j['style']}-{j['frame']}-{a.tag}.jpg"), overlay(o, f'{clay}/guide-plate.png', ids_png, ids_json, lab), [cv2.IMWRITE_JPEG_QUALITY, 85])
        cv2.imwrite(os.path.join(a.out, f"plate-{j['style']}-{a.room}-{j['frame']}-{a.tag}.jpg"), cv2.resize(cv2.imread(o), (1920, 1080)), [cv2.IMWRITE_JPEG_QUALITY, 88])
        idx['frames'].setdefault(j['id'], {})[a.tag] = dict(camfit=cf, ledger_id=tid, usd=est, lens=a.lens, prep=a.prep, wide=a.wide,
                                                              image2=ref if a.prep else None, adhoc=j.get('adhoc'),
                                                              compose=comp and dict(relight=comp['step1_relight'], plaster=comp['step2_plaster_ab'] and comp['step2_plaster_ab']['after_median_ab']))
        json.dump(idx, open(idx_p, 'w'), ensure_ascii=False, indent=1)
        print(tid, cf, flush=True)
    print('spent', round(spent(), 4))


if __name__ == '__main__':
    main()
