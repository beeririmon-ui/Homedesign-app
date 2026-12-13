"""recolour_batch.py <spec.json> [--only <cfg>,<cfg>] [--out <run.json>]: a batch of code recolours (0 tokens) on any live tour frame, with
the room-wheel gates on each option (FB82, render-agent 2026-12-13). Everything is written to the scratch ($WR/rooms/<cfg>/opt/); the repo
is read only here (publish.py writes the options that passed).

spec.json: a list of items, each {key, cfg (a room.py key: `<config>.<style>`), mslot (the manifest slot), card, colorway, sku,
from_hex, to_hex (the card's option values), mode (linear | lab), source ('default' | 'option-of-card'), fails[] (the data gate's)}.
An item whose `fails` is not empty is not run (it is reported as it is).

Per option, the gates (room-wheel 6, studio-stills 4):
  data      the colour is a SKU of the same card, the hex is the card's value (no photograph read), dE00 >= 6 between the two colours
  dE        the option's main colour (the lit body: the 30-80 L* percentile band of the opaque core, pre-grade) against the card's colour
            under the room's own light: the default's measured colour x (to / from) in linear light. dE00 <= 5. And the option's
            exposure-matched dE00 against its card colour no more than 5 above the default's against its own (room-wheel: the colour as
            close to its SKU as the default is to its own)
  RND2      0 changed pixels outside the option's region (its alpha and shadow, and the default rows'), on the pre-grade and display canvas
  shadow    the default's shadow, unchanged (the same array)
  pasted    the pasted test on the option row over the stack below it, against the default row the same way: its score not above the
            default's (+0.05), and no BLACK of its own; a BLACK is answered once with a toe (the black lifted to the plate's p0.5, fixes.py)
  pix       pixcheck.py (supplier pixels) on the layer at x1 and on a x3 crop of it: `no copy` both (`no photos` is not a pass)
Writes per item $WR/rooms/<cfg>/opt/<key>-layer.png, -shadow.png, <key>.json, and x1/x2 crops for the sheet ($WR/rooms/<cfg>/crops/)."""
import json, os, sys, subprocess, time
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edit as ED  # noqa: E402
from recolour_layer import recolour_rgba, product_weight, hex_lab, lab_lin, lin, srgb, method_text  # noqa: E402
from room import F  # noqa: E402
from hd_paths import CODE, TOOLS, WR, ST  # noqa: E402
sys.path.insert(0, os.path.join(CODE, 'assets/renders/wheel-studio/warm-modern/tools'))
from common import de00, main_colour  # noqa: E402
sys.path.insert(0, os.path.join(TOOLS, 'finish'))
import pasted_test as P  # noqa: E402

PIX = os.path.join(TOOLS, 'stills', 'pixcheck.py')
SUP = os.path.join(TOOLS, 'stills', 'sup.py')
GRAIN_SIGMA = 0.8
lab8 = lambda rgb8: cv2.cvtColor(rgb8.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)


def core_of(L):
    return cv2.erode((L[..., 3] == 255).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)


def body_colour(rows, wts=None):
    """the main colour of rows' opaque cores (pre-grade layer RGB); with wts, only where the product weight is over 0.9 (a pot, not its plant)"""
    px = np.concatenate([lab8(L[..., :3])[core_of(L) & (True if wts is None else (wts[k] > 0.9))] for k, L in enumerate(rows)]) if rows else np.zeros((0, 3))
    if len(px) < 50:
        return None
    return main_colour(px)


def exp_matched(c_o, c_s):
    """studio-stills' exposure-matched dE00: the card colour scaled in linear light to the render's luminance"""
    lo, ls = lab_lin(c_o), lab_lin(c_s)
    Y = lambda v: float(v @ [0.2126, 0.7152, 0.0722])
    k = Y(lo) / max(Y(ls), 1e-6)
    c = cv2.cvtColor(np.float32(np.clip(srgb(ls * k), 0, 1))[None, None], cv2.COLOR_RGB2Lab)[0, 0]
    return round(float(de00(c_o, c)), 2)


def toe(L, black_L):
    """the black lifted to black_L (L*) with a soft toe, in linear light, the hue kept (fixes.py `toe`)"""
    rgb = lin(L[..., :3].astype(np.float64) / 255)
    Y = rgb @ [0.2126, 0.7152, 0.0722]
    Yb = float(lab_lin([black_L, 0, 0]) @ [0.2126, 0.7152, 0.0722])
    Y2 = Y + Yb * np.exp(-Y / max(Yb, 1e-6))
    k = (Y2 / np.maximum(Y, 1e-6))[..., None]
    new = np.where(Y[..., None] > 1e-6, rgb * k, Yb)
    Ln = L.copy()
    Ln[..., :3] = np.where(L[..., 3:4] > 0, np.clip(np.rint(srgb(np.clip(new, 0, 1)) * 255), 0, 255), 0).astype(np.uint8)
    return Ln


POT_SLOTS = ('planter', 'floor-planter', 'ledge-planter')


def pot_top(L):
    """the pot's top row in a planter layer that holds the plant: going up from the base, the first row narrower than 35 % of the pot's
    width (the trunk), less a margin for the rim. -> (row or None, note)"""
    a = L[..., 3] > 128
    w = a.sum(1); ys = np.nonzero(w)[0]
    if not len(ys):
        return None, 'empty layer'
    y1 = ys.max(); base = int(np.percentile(w[max(ys.min(), y1 - 40):y1 + 1], 90))
    ref = base
    for y in range(y1, ys.min() - 1, -1):
        ref = max(ref, int(w[y]))
        if w[y] < 0.35 * ref and y1 - y > 20:
            return y + 2, f'pot only: rows below {y + 2} (the trunk narrows to {int(w[y])} px of the pot\'s {ref})'
    return None, 'no narrowing between the pot and the plant found: the layer may be the pot alone or the plant may hide the rim'


def below_of(r, i):
    """the canvas under row i (its shadow not yet), composed as the stack's formula (pre-grade, no lights)"""
    o = r.base.astype(np.float64)
    for L, S in r.layers[:i]:
        a = L[..., 3:4].astype(np.float64) / 255
        o = o * (S.astype(np.float64) / 255)
        o = L[..., :3] * a + o * (1 - a)
    return np.clip(np.rint(o), 0, 255).astype(np.uint8)


def pasted(r, i, L, S, below):
    st = dict(key=r.key, frame_box=r.frame_box, entries=[dict(name=r.rows[i]['slot'], slot=r.rows[i]['slot'], product=r.rows[i].get('product'))])
    row = P.run_test(st, below, [(L, S)], r.lights, label='x')['rows'][0]
    return {k: v for k, v in row.items() if k not in ('sigma',)}


def pixcheck(png, card, alpha=None):
    out = subprocess.run(['python3.12', '-I', '-B', PIX, png, card] + ([alpha] if alpha else []), capture_output=True, text=True)
    try:
        return json.loads(out.stdout.strip().splitlines()[-1])
    except Exception:
        return dict(verdict='error', err=(out.stderr or out.stdout)[-300:])


def verdict_of(p):
    return p.get('verdict') or p.get('result') or ''


def run_frame(cfg, items, log):
    os.makedirs(f'{WR}/rooms/{cfg}/opt', exist_ok=True); os.makedirs(f'{WR}/rooms/{cfg}/crops', exist_ok=True)
    r, pre0, disp0 = ED.room_cache(cfg)
    cache_bd = {}
    res = []
    for it in items:
        t0 = time.time()
        rec = dict(key=it['key'], cfg=cfg, slot=it['mslot'], card=it['card'], colorway=it['colorway'], sku=it.get('sku'), from_hex=it['from_hex'],
                   to_hex=it['to_hex'], mode=it.get('mode'), gates={}, fails=list(it.get('fails') or []))
        if rec['fails']:
            res.append(rec); continue
        idx = r.idx(it['mslot'])
        if not idx:
            rec['fails'].append(f"the frame has no default row of {it['mslot']}"); res.append(rec); continue
        if it['source'] == 'default':
            src = [r.layers[i] for i in idx]; swap_at = idx; drop = set()
            src_rows = [r.rows[i] for i in idx]
            if sorted({str(x.get('product', '')) for x in src_rows}) != sorted(it.get('default_products') or [it['card']]) and \
                    any(not str(x.get('product', '')).startswith(it['card']) for x in src_rows):
                rec['fails'].append(f"the default row is {src_rows[0].get('product')}, not a layer of {it['card']}"); res.append(rec); continue
        else:
            ex = list(it.get('option_rows') or []) or [x for x in r.extra_rows if x['slot'] == it['mslot'] and str(x.get('product', '')).startswith(it['card'])]
            if not ex:
                rec['fails'].append(f"no layer of {it['card']} in the frame (not its default, not one of its options): a colour needs the model's own layer (an edit)")
                res.append(rec); continue
            x = ex[0]
            Lx = ED.rd(r.path(x['layer']), 'RGBA'); Sx = ED.rd(r.path(x['shadow']), 'RGB') if x.get('shadow') else np.full(Lx.shape[:2] + (3,), 255, np.uint8)
            src = [(Lx, Sx)]; swap_at = [idx[0]]; drop = set(idx[1:]); src_rows = [x]
            rec['source_row'] = dict(product=x.get('product'), layer=x['layer'])
        rec['source'] = it['source']; rec['source_layers'] = [x['layer'] for x in src_rows]; rec['source_shadows'] = [x.get('shadow') for x in src_rows]
        cf, ct = hex_lab(it['from_hex']), hex_lab(it['to_hex'])
        bk = idx[0]
        if bk not in cache_bd:
            below = below_of(r, bk)
            cache_bd[bk] = (below, pasted(r, bk, *r.layers[bk], below))
        below, p_def = cache_bd[bk]
        # the product only (not the room margin the cut kept round it), the fine grain kept at its own amplitude
        # linear light for every colour (the room's light moves a* b* its own way, so a lab shift drifts: the 1-beige runner went pink);
        # lab (a soft shoulder) only where linear would clip more than 0.5 % of the product
        mode = 'linear'
        wts = []
        for L, S in src:
            under = np.clip(np.rint(below.astype(np.float64) * S / 255), 0, 255).astype(np.uint8)
            wts.append(product_weight(L, under))
        pot_note = None
        if it['mslot'] in POT_SLOTS:      # a planter's layer holds the plant too: only the pot (rows from its base up to where the trunk narrows)
            for k, (L, _) in enumerate(src):
                top, pot_note = pot_top(L)
                if top is None:
                    rec['fails'].append('pot: ' + pot_note); break
                yy = np.arange(L.shape[0])[:, None].astype(np.float64)
                wts[k] = wts[k] * np.clip((yy - top) / 3.0, 0, 1)
            if rec['fails']:
                res.append(rec); continue
            rec['pot'] = pot_note
        new = [recolour_rgba(L, 'linear', cf, ct, weight=w, keep_grain=GRAIN_SIGMA) for (L, _), w in zip(src, wts)]
        if sum(n[2] for n in new) > 0.005 * sum(int((L[..., 3] > 0).sum()) for L, _ in src):
            mode = 'lab'
            new = [recolour_rgba(L, 'lab', cf, ct, weight=w, keep_grain=GRAIN_SIGMA) for (L, _), w in zip(src, wts)]
        it = dict(it, mode=mode); rec['mode'] = mode
        rows_new = [(n[0], S) for n, (_, S) in zip(new, src)]
        rec['factors'] = [round(float(v), 4) for v in new[0][1]]; rec['clipped_px'] = int(sum(n[2] for n in new))
        # the pasted test: default row vs option row, each over the stack below it
        p_opt = pasted(r, bk, *rows_new[0], below)
        toe_note = None
        if (p_opt.get('black') or {}).get('below_by', 0) > 1.5 and (p_def.get('black') or {}).get('below_by', 0) <= 1.5:
            bl = p_opt['black']['plate_p05_L']
            rows_new = [(toe(L, bl), S) for L, S in rows_new]
            toe_note = f"toe: the black lifted to the plate's p0.5 L* {bl} (it was {p_opt['black']['p05_L']})"
            p_opt = pasted(r, bk, *rows_new[0], below)
        sc_d, sc_o = p_def.get('score', 0) or 0, p_opt.get('score', 0) or 0
        own_black = any(f.startswith('BLACK') for f in p_opt.get('fails', [])) and not any(f.startswith('BLACK') for f in p_def.get('fails', []))
        rec['gates']['pasted'] = dict(ok=bool(sc_o <= sc_d + 0.05 and not own_black), score=sc_o, default_score=sc_d, fails=p_opt.get('fails'),
                                      default_fails=p_def.get('fails'), sharp=p_opt.get('sharp_ratio'), grain=p_opt.get('grain_ratio'),
                                      default_grain=p_def.get('grain_ratio'), black=p_opt.get('black'), toe=toe_note)
        # dE: the option against the card's colour under the room's light (the default's measured colour x to / from)
        d_c = body_colour([L for L, _ in src], wts); o_c = body_colour([L for L, _ in rows_new], wts)
        if d_c is None or o_c is None:
            rec['gates']['dE'] = dict(ok=False, why='no opaque core to measure')
        else:
            T = lab_lin(d_c) / np.maximum(lab_lin(cf), 1e-4)
            pred = cv2.cvtColor(np.float32(np.clip(srgb(np.clip(T * lab_lin(ct), 0, 1)), 0, 1))[None, None], cv2.COLOR_RGB2Lab)[0, 0]
            dr = round(float(de00(o_c, pred)), 2)
            dd, do = exp_matched(d_c, cf), exp_matched(o_c, ct)
            rec['gates']['dE'] = dict(ok=bool(dr <= 5 and do <= dd + 5), de00_room=dr, option_lab=[round(float(v), 1) for v in o_c], predicted_lab=[round(float(v), 1) for v in pred],
                                      default_lab=[round(float(v), 1) for v in d_c], card_from_lab=[round(float(v), 1) for v in cf], card_to_lab=[round(float(v), 1) for v in ct],
                                      default_vs_card_exp=dd, option_vs_card_exp=do)
        # RND2 on the pre-grade and display canvas
        swap = {i: rn for i, rn in zip(swap_at, rows_new)}
        p2, d2 = r.compose(swap=swap, drop=drop)
        reg = np.zeros(pre0.shape[:2], bool)
        for L, S in rows_new + [r.layers[i] for i in idx]:
            reg |= (L[..., 3] > 0) | (S < 255).any(2)
        chg_p, chg_d = (p2 != pre0).any(2), (d2 != disp0).any(2)
        rec['gates']['rnd2'] = dict(ok=bool(not (chg_p & ~reg).any() and not (chg_d & ~reg).any()), pre_outside_px=int((chg_p & ~reg).sum()),
                                    display_outside_px=int((chg_d & ~reg).sum()), display_changed_px=int(chg_d.sum()))
        rec['gates']['shadow'] = dict(ok=all(np.array_equal(S, S0) for (_, S), (_, S0) in zip(rows_new, src)), note="the default's shadow, unchanged")
        # files
        od = f'{WR}/rooms/{cfg}/opt'
        files = []
        for k, (L, S) in enumerate(rows_new):
            sfx = '' if len(rows_new) == 1 else f'-{k + 1}'
            Image.fromarray(L, 'RGBA').save(f'{od}/{it["key"]}-layer{sfx}.png'); Image.fromarray(S).save(f'{od}/{it["key"]}-shadow{sfx}.png')
            files.append(dict(layer=f'{od}/{it["key"]}-layer{sfx}.png', shadow=f'{od}/{it["key"]}-shadow{sfx}.png'))
        rec['files'] = files
        # pix at x1 and on a x3 crop
        L0 = rows_new[0][0]
        ys, xs = np.nonzero(L0[..., 3] > 0)
        x0, y0, x1, y1 = int(max(0, xs.min() - 8)), int(max(0, ys.min() - 8)), int(min(L0.shape[1], xs.max() + 9)), int(min(L0.shape[0], ys.max() + 9))
        rec['bbox_px'] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
        c3 = cv2.resize(L0[y0:y1, x0:x1], ((x1 - x0) * 3, (y1 - y0) * 3), interpolation=cv2.INTER_CUBIC)
        Image.fromarray(c3, 'RGBA').save(f'{od}/{it["key"]}-x3.png')
        p1, p3 = pixcheck(files[0]['layer'], it['card']), pixcheck(f'{od}/{it["key"]}-x3.png', it['card'])
        rec['gates']['pix'] = dict(ok=verdict_of(p1) == 'no copy' and verdict_of(p3) == 'no copy', x1=p1, x3=p3)
        os.remove(f'{od}/{it["key"]}-x3.png')
        # crops for the sheets: display canvas, the option and the default, around the region
        pad = 60; H, W = d2.shape[:2]
        bx = [max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)]
        rec['crop_box'] = bx
        Image.fromarray(d2[bx[1]:bx[3], bx[0]:bx[2]]).save(f'{WR}/rooms/{cfg}/crops/{it["key"]}.png')
        if not os.path.exists(f'{WR}/rooms/{cfg}/crops/default-{it["mslot"]}.png'):
            Image.fromarray(disp0[bx[1]:bx[3], bx[0]:bx[2]]).save(f'{WR}/rooms/{cfg}/crops/default-{it["mslot"]}.png')
            json.dump(bx, open(f'{WR}/rooms/{cfg}/crops/default-{it["mslot"]}.json', 'w'))
        rec['method'] = (method_text(it['mode'], "card option colours' (the SKU values' hex, no photograph)") +
                         f"; on the product only (the room margin of the cut's edge band kept: product_weight), the fine grain (sigma {GRAIN_SIGMA} px) kept at its amplitude"
                         + (f'; {toe_note}' if toe_note else ''))
        rec['fails'] += [f'{g}: ' + json.dumps({k: v for k, v in d.items() if k != 'ok'}, ensure_ascii=False)[:240] for g, d in rec['gates'].items() if not d.get('ok')]
        rec['secs'] = round(time.time() - t0, 1)
        json.dump(rec, open(f'{od}/{it["key"]}.json', 'w'), indent=1, ensure_ascii=False)
        log(f"{cfg} {it['key']} {'PASS' if not rec['fails'] else 'FAIL ' + rec['fails'][0][:140]} ({rec['secs']}s)")
        res.append(rec)
    return res


def main():
    spec = json.load(open(sys.argv[1]))
    opt = dict(zip(sys.argv[2::2], sys.argv[3::2]))
    only = set(opt['--only'].split(',')) if opt.get('--only') else None
    out = opt.get('--out') or f'{WR}/run.json'
    done = json.load(open(out)) if os.path.exists(out) else {}
    cards = sorted({x['card'] for x in spec if not x.get('fails')})
    subprocess.run(['python3.12', '-I', '-B', SUP] + cards, capture_output=True, text=True)   # supplier photos into the scratch, for pixcheck
    order = []
    for x in spec:
        if x['cfg'] not in order:
            order.append(x['cfg'])
    log = lambda s: print(s, flush=True)
    for cfg in order:
        if only and cfg not in only:
            continue
        if not only and cfg in done and len(done[cfg]) == sum(1 for x in spec if x['cfg'] == cfg):
            continue        # resumed: this frame is done
        done[cfg] = run_frame(cfg, [x for x in spec if x['cfg'] == cfg], log)
        json.dump(done, open(out, 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    if sys.argv[1:2] in (['-h'], ['--help'], []):
        print(__doc__); raise SystemExit(0)
    main()
