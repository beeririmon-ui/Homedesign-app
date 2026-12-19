"""plates_gemini.py: FB119 empty-room plates on Gemini (nano-banana-2) for the frames Seedream does not reach
(owner FB121/FB122, 2026-12-18: "המשך בשניהם עד סיום הקרדיט").

usage: HD_SCRATCH=... python3 scripts/render/plates_gemini.py --room hall [--ids id,id] --cap-usd 79 --out <review dir> [--tag t0]
Prompt = the plate rules + the FB118 spec of the style/room (docs/proposals/fb118-room-architecture-2026-12-18.json:
window, ceiling, floor, walls, door, fixed furniture, prompt_keywords, wow, light, negative + negative_common)
+ the frame-fraction coordinates of the clay lines (clay_lines.py). Image 1 = the FB119 clay guide-plate only.
Gate: masks.camfit with the clay ids (advisory) + an overlay sheet for the eye check. Spend is logged in
status/render-ledger.json (gemini_run.Ledger), and the run stops before a call that would pass --cap-usd.
"""
import argparse, json, os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gemini_run as g, masks, clay_lines as LN  # noqa: E402

ARCH = 'docs/proposals/fb118-room-architecture-2026-12-18.json'
ROOM_KEY = {'hall': 'entry'}
HEAD = ("Image 1 IS the camera and the geometry of the room, a flat clay render from the exact camera we need. "
        "Make it a photoreal interior photograph by re-surfacing every plane with the real materials below. "
        "Keep its position, lens, horizon and framing exactly: do not widen, crop, zoom, tilt, move back or recompose; "
        "if the view is close or cropped, keep it so. Every door, opening and window stays exactly where image 1 has it, with the same size; a wall stays a wall. Every line stays where image 1 draws it "
        "(x, y = fractions of the frame from the top-left):\n")
TAIL = ("\nEmpty room: architecture and fixed furniture only. No product of any kind and no props: no rug, runner, mat, "
        "curtain, blind, lamp, table lamp, wall light, sconce, picture light, coat hooks, wall hooks, peg rail items, art, mirror, plant, vase, basket, tray, book, cushion, throw or objects; every "
        "shelf, niche, sill and surface empty. No lamp is lit. 24 mm, level camera, straight verticals. Editorial interior "
        "photograph, photoreal. No people, no text, no watermark, no extra window or door.")


def spec_text(arch, style, room):
    s = arch['styles'][style]['rooms'][ROOM_KEY.get(room, room)]
    w = s.get('window') or {}
    ff = s.get('fixed_furniture') or {}
    ff = '; '.join(f'{k}: {v}' for k, v in ff.items()) if isinstance(ff, dict) else str(ff)
    ce = s.get('ceiling') or {}
    lt = s.get('light') or {}
    neg = list(arch.get('negative_common') or []) + list(s.get('negative') or [])
    parts = [
        f"Window: {w.get('type', '')}; frame {w.get('frame', '')}." if w else '',
        f"Ceiling: {ce.get('type', '')} (details {json.dumps(ce.get('details', {}), ensure_ascii=False)})." if ce else '',
        f"Floor: {s.get('floor', '')}.", f"Walls: {s.get('walls', '')}.", f"Doors: {s.get('door', '')}.",
        f"Fixed furniture, part of the room, not sold: {ff}." if ff else '',
        'Character: ' + ', '.join(s.get('prompt_keywords') or []) + '.',
        f"The signature of this room: {s.get('wow', '')}.",
        f"Light: {lt.get('time', '')}; {lt.get('sun_dir', '')}." if lt else '',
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
    a = ap.parse_args()
    os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    arch = json.load(open(ARCH))
    jobs = [json.loads(l.strip().rstrip(',')) for l in open('status/render-jobs.json') if l.startswith('{"id"')]
    want = set(a.ids.split(',')) if a.ids else None
    sel = [j for j in jobs if j['stage'] == 'plate' and j['room'] == a.room and (not want or j['id'] in want)]
    main_p = g.C.rp(g.CFG['ledger_file'])
    L = g.Ledger(os.path.abspath(a.ledger) if a.ledger else main_p)
    spent = (lambda: L.d['spent_usd'] + (json.load(open(main_p)).get('spent_usd', 0) if a.ledger else 0))
    os.makedirs(a.out, exist_ok=True)
    idx_p = os.path.join(a.out, 'index.json')
    idx = json.load(open(idx_p)) if os.path.exists(idx_p) else dict(room=a.room, lane='gemini nano-banana-2', frames={})
    model = g.CFG['models']['nano-banana-2']['id']
    pr = g.CFG['prices_usd'][model]
    est = round(pr['out']['2K'] + (1120 + 1600) * pr['in_per_mtok'] / 1e6, 4)
    for j in sel:
        clay = os.path.dirname(g.expand(j['output'])) + '/clay'
        ids_png, ids_json = f"{clay}/ids-{j['frame']}.png", f"{clay}/ids-{j['frame']}.json"
        if not os.path.exists(f'{clay}/guide-plate.png'):
            print(j['id'], 'no clay'); continue
        if spent() + est > a.cap_usd:
            print('cap stop', spent()); break
        tid = f"FB119G-{a.tag}-{j['id']}"
        prompt = (HEAD + '\n'.join('- ' + x for x in LN.lines(clay, j['frame'])) + '\n' +
                  (a.framing + '\n' if a.framing else '') +
                  f"Empty {a.room} of the {j['style']} house, frame {j['frame']}.\n" + spec_text(arch, j['style'], a.room) + TAIL.replace('24 mm', a.lens))
        payload = dict(model=model, input=[dict(type='text', text=prompt), dict(type='image', mime_type='image/png', data=g._b64(f'{clay}/guide-plate.png'))],
                       response_modalities=['image'], response_format=dict(type='image', aspect_ratio='16:9', image_size='2K'))
        L.set(tid, state='sending', model=model, cost_usd=est, attempts=1, started=g.now(), note='FB119 plate on Gemini (FB121/FB122)')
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
        o = os.path.join(os.path.dirname(g.expand(j['output'])), f'plate-fb119g-{a.tag}.png')
        open(o, 'wb').write(img)
        cf = masks.camfit(o, f'{clay}/guide-plate.png', ids_png=ids_png, ids_json=ids_json)
        L.set(tid, state='generated', output=o, gates=dict(camfit=cf), finished=g.now())
        lab = f"{j['style']} {j['frame']} {a.tag} camfit {cf['median_px']}/{cf['p90_px']} ({cf.get('scope', '')[:5]}, advisory)"
        cv2.imwrite(os.path.join(a.out, f"ov-{j['style']}-{j['frame']}-{a.tag}.jpg"), overlay(o, f'{clay}/guide-plate.png', ids_png, ids_json, lab), [cv2.IMWRITE_JPEG_QUALITY, 85])
        cv2.imwrite(os.path.join(a.out, f"plate-{j['style']}-{a.room}-{j['frame']}-{a.tag}.jpg"), cv2.resize(cv2.imread(o), (1920, 1080)), [cv2.IMWRITE_JPEG_QUALITY, 88])
        idx['frames'].setdefault(j['id'], {})[a.tag] = dict(camfit=cf, ledger_id=tid)
        json.dump(idx, open(idx_p, 'w'), ensure_ascii=False, indent=1)
        print(tid, cf, flush=True)
    print('spent', round(spent(), 4))


if __name__ == '__main__':
    main()
