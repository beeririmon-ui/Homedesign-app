"""publish.py <config.json>: a room's round-1 wheels into the repo (assets/ only): the option layers and shadows next to the room's,
a wheels manifest next to the current one (the M0-W `<slot>.wheel` format, one block per slot, and a `wheels` index), the studio stills
(png 1024 + webp 512) and their entries in the studio manifest, the prompt records, and assets/manifest.json.

FB82 (2026-12-13, render-agent): any style and any live frame (room.py's `<config>.<style>` keys), and later rounds without touching
the earlier files. Config keys, all optional (without them, the behaviour of rounds 1-2):
  files_dir      a folder under the frame's layers folder for the round's files (`fb82`): <files_dir>/layers/<frame>/<slot>/<product>.png
                 and <files_dir>/shadows/<frame>/<slot>/<product>.png (new files only; an existing file is never overwritten)
  minimal        true: the wheels manifest holds only this round's wheels (id, frame, room, style, wheels, <slot>.wheel, wheels_<round>),
                 not a copy of the frame's manifest (the site merges a frame's wheel manifests by slot)
  studio_dir     the style's studio folder (default assets/renders/wheel-studio/<style of the frame>)
  studio_manifest_out  write the round's studio rows to this new file (variants format) instead of the style's manifest.json
An option {"code_record": "<abs path of recolour_batch.py's record>"} is a code recolour: its files and gates from that record (rows of
several layers: `rows`). A studio entry {"code_src": "<abs png>", "check": {...}} is a still recoloured in code (no supplier pixel)."""
import json, os, sys, hashlib, glob, shutil, copy
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edit as ED
from room import Room
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
REPO = ED.REPO; WR = ED.WR
DATE = '2026-11-28'
BRIEF = 'briefs/wm-wheels-round1-2026-11-28.md'
PLAN = 'docs/proposals/wm-wheels-plan-2026-11-28.md'
PDIR = 'assets/prompts/wm-wheels-r1-2026-11-28'
STUDIO = 'assets/renders/wheel-studio/warm-modern'
STATUS = "not QA'd; HD_PUBLIC=0 only (rule 7)"
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rel = lambda p: os.path.relpath(p, REPO)
from hd_paths import CODE  # noqa: E402
sys.path.insert(0, os.path.join(CODE, STUDIO, 'tools'))
from common import de00, main_colour, lab as lab_c  # noqa  (the FB20 check's own helpers)


def card_file(cid):
    f = glob.glob(f'{REPO}/data/products/**/{cid}.json', recursive=True)
    return rel(f[0]) if f else None


def sku_of(cid, match):
    f = card_file(cid)
    if not f or not match:
        d = json.load(open(REPO + '/' + f)) if f else {}
        return (d.get('supplier') or {}).get('sku')
    d = json.load(open(REPO + '/' + f))
    for s in ((d.get('options') or {}).get('skus') or []):
        if all(str(s.get('values', {}).get(k)) == str(v) for k, v in match.items()):
            return s.get('id')
    return (d.get('supplier') or {}).get('sku')


def asset(entries, **kw):
    p = REPO + '/' + kw['path']
    kw.update(sha256=sha(p), bytes=os.path.getsize(p))
    entries.append(kw)


def studio_check(png, mask, sku_jpg, box):
    o = np.asarray(Image.open(png).convert('RGB')).astype(np.float32) / 255
    m = np.asarray(Image.open(mask).convert('L')) > 127
    m = cv2.erode(m.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
    s = np.asarray(Image.open(sku_jpg).convert('RGB')).astype(np.float32) / 255
    h, w = s.shape[:2]
    sb = s[int(box[1] * h):int(box[3] * h), int(box[0] * w):int(box[2] * w)]
    c_o = main_colour(lab_c(o), m); c_r = main_colour(lab_c(sb))
    # exposure-matched: the SKU photo's colour scaled in linear light to the render's L* (the SKU photos are lifestyle shots)
    lin = lambda x: np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - 0.055)
    rgb_r = cv2.cvtColor(c_r[None, None].astype(np.float32), cv2.COLOR_Lab2RGB)[0, 0]
    best = (99, 1.0)
    for k in np.linspace(0.3, 3.0, 271):
        c = cv2.cvtColor(np.clip(srgb(lin(rgb_r) * k), 0, 1)[None, None].astype(np.float32), cv2.COLOR_RGB2Lab)[0, 0]
        if abs(c[0] - c_o[0]) < abs(best[0]):
            best = (c[0] - c_o[0], k, c)
    return dict(render_lab=[round(float(v), 1) for v in c_o], sku_lab=[round(float(v), 1) for v in c_r], de00=round(de00(c_o, c_r), 2),
                de00_exposure_matched=round(de00(c_o, best[2]), 2), exposure_k=round(float(best[1]), 3))


def main(cfg):
    C = json.load(open(cfg))
    # the round's settings come from the config (round 1's are the defaults): date, brief, plan, prompts_dir, status, round ('r2': the
    # block wheels_r2 and the id suffix -wheels-r2) and base_manifest (round 2 on: the frame's current wheels manifest, so its wheels stay)
    global DATE, BRIEF, PLAN, PDIR, STATUS
    DATE, BRIEF, PLAN, PDIR, STATUS = C.get('date', DATE), C.get('brief', BRIEF), C.get('plan', PLAN), C.get('prompts_dir', PDIR), C.get('status', STATUS)
    RND = C.get('round', 'r1'); RL = 'round 1' if RND == 'r1' else (f'round {RND[1:]}' if RND[1:].isdigit() else RND); TN = 'wr1 tools' if RND == 'r1' else 'assets/renders/tools/wheel'
    r = Room(C['room']).load()
    folder = r.folder
    STYLE = getattr(r, 'style', 'warm-modern')
    global STUDIO
    STUDIO = C.get('studio_dir') or f'assets/renders/wheel-studio/{STYLE}'
    FD = C.get('files_dir')
    fsub = (lambda kind, slot: f'{FD}/{kind}/{r.frame_key}/{slot}') if FD else (lambda kind, slot: f'{kind}/{slot}')
    base = os.path.join(os.path.dirname(r.man_path), C['base_manifest']) if C.get('base_manifest') else r.man_path
    if C.get('minimal'):
        man = dict(id=r.m.get('id') or C['room'], frame=r.frame_key, room=C['room_dir'], style=STYLE, canvas=r.m.get('canvas'),
                   note=f'{RL}: only this round\'s wheels; the frame\'s layers are its manifest\'s ({os.path.relpath(r.man_path, folder)}), unchanged')
    else:
        man = copy.deepcopy(r.m) if base == r.man_path else json.load(open(base))
    entries = []
    os.makedirs(REPO + '/' + PDIR, exist_ok=True)
    _j = lambda p: json.load(open(p)) if os.path.exists(p) else {}
    edits = _j(f'{WR}/prompts/edits.json')
    wheels = dict(man.get('wheels') or {})
    NO_SHADOW = 'virtual/no-shadow.png'      # the site's name for a row without a shadow (make-tour-room.ts, MOCK24)
    for W in C['wheels']:
        slot = W['slot']
        i = r.idx(slot)[0]; row = r.rows[i]
        own = [r.rows[k] for k in r.idx(slot)]
        sets = {}
        for o in W['options']:
            prod = o['product']
            prods = [dict(card_id=o.get('card_id', prod), card=card_file(o.get('card_id', prod)), sku=sku_of(o.get('card_id', prod), o.get('match')),
                          option=o.get('option', {}), role=o.get('role', slot))]
            st = dict(products=prods, default=bool(o.get('default')), studio=o.get('studio'))
            if o.get('default') and len(own) > 1:     # a slot drawn by several rows (MB1's sconces): the set is all of them
                st.update(rows=[dict(layer=x['layer'], shadow=x.get('shadow') or NO_SHADOW) for x in own], source='the frame\'s own default rows (unchanged)')
            elif o.get('default'):
                st.update(layer=row['layer'], shadow=row.get('shadow') or NO_SHADOW, alpha_px=row.get('alpha_px'), shadow_px=row.get('shadow_px'), bbox_px=row.get('bbox_px'),
                          source='the frame\'s own default layer (unchanged)')
            elif o.get('code_record'):   # FB82: a code recolour of recolour_batch.py, its gates in its record
                cr = json.load(open(o['code_record']))
                rows_out = []
                for k, fr in enumerate(cr['files']):
                    sfx = '' if len(cr['files']) == 1 else f'-{k + 1}'
                    lay_rel = f'{fsub("layers", slot)}/{prod}{sfx}.png'; sh_rel = f'{fsub("shadows", slot)}/{prod}{sfx}.png'
                    for rr in (lay_rel, sh_rel):
                        if os.path.exists(f'{folder}/{rr}'):
                            raise SystemExit(f'{rr} exists: a round writes new files only')
                        os.makedirs(os.path.dirname(f'{folder}/{rr}'), exist_ok=True)
                    L = np.asarray(Image.open(fr['layer']).convert('RGBA')); S = np.asarray(Image.open(fr['shadow']).convert('RGB'))
                    Image.fromarray(L, 'RGBA').save(f'{folder}/{lay_rel}', optimize=True)
                    src_sh = (cr.get('source_shadows') or [row.get('shadow')])[min(k, len(cr.get('source_shadows') or [None]) - 1)] if cr.get('source_shadows') else row.get('shadow')
                    sh_mode = Image.open(r.path(src_sh)).mode if src_sh else 'L'
                    (Image.fromarray(S[..., 0]) if sh_mode == 'L' else Image.fromarray(S)).save(f'{folder}/{sh_rel}', optimize=True)
                    ys, xs = np.nonzero(L[..., 3])
                    rows_out.append(dict(layer=lay_rel, shadow=sh_rel, alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()),
                                         shadow_px=int((S < 255).any(2).sum()), bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]))
                    asset(entries, id=f'{C["prefix"]}-{slot}-{prod}{sfx}', path=rel(f'{folder}/{lay_rel}'), kind=f'{slot} wheel option layer RGBA (straight alpha), {RL}, colour in code',
                          room=C['room_dir'], style=STYLE, slot=slot, created=DATE, model='code', tokens=0, status=STATUS, prompts=f'{PDIR}/{C["prefix"]}-{slot}-{prod}.json')
                    asset(entries, id=f'{C["prefix"]}-{slot}-{prod}{sfx}-shadow', path=rel(f'{folder}/{sh_rel}'), kind=f'{slot} wheel option shadow (the source layer\'s, unchanged), {RL}',
                          room=C['room_dir'], style=STYLE, slot=slot, created=DATE, model='code', tokens=0, status=STATUS, prompts=f'{PDIR}/{C["prefix"]}-{slot}-{prod}.json')
                if len(rows_out) == 1:
                    st.update(rows_out[0])
                else:
                    st['rows'] = rows_out
                g = cr['gates']
                st.update(source=cr['method'], prompt_record=f'{PDIR}/{C["prefix"]}-{slot}-{prod}.json', rnd2=g['rnd2'], pasted=g['pasted'], pix=g['pix'] and dict(x1=g['pix']['x1'].get('verdict'), x3=g['pix']['x3'].get('verdict')),
                          colour=dict(card_from_hex=cr['from_hex'], card_to_hex=cr['to_hex'], sku_from_lab=g['dE'].get('card_from_lab'), sku_to_lab=g['dE'].get('card_to_lab'),
                                      factors=cr.get('factors'), mode=cr.get('mode'), de=g['dE']), cut=dict(refit=[]), source_layers=cr.get('source_layers'))
                if o.get('note'):
                    st['note'] = o['note']
                rec = dict(asset_id=f'{C["prefix"]}-{slot}-{prod}', date=DATE, brief=BRIEF, plan=PLAN, room=C['room'], frame=r.frame_key, slot=slot, product=prod,
                           card=prods[0]['card'], sku=prods[0]['sku'], option=prods[0]['option'],
                           job=dict(model='code', tokens=0, tool='assets/renders/tools/wheel/recolour_batch.py (recolour_layer.recolour_rgba, product_weight)', record=cr),
                           seed='code (deterministic)', references_policy='no photograph is an input: the colours are the card\'s own option values (hex); no supplier pixel is in a layer or a committed file')
                json.dump(rec, open(f'{REPO}/{st["prompt_record"]}', 'w'), indent=1, ensure_ascii=False)
            elif o.get('existing'):
                V = [v for v in r.m.get('variants', []) if v.get('product') == prod and v.get('slot') == slot]
                if not V:
                    raise SystemExit(f'no existing variant {prod} in {slot}')
                v = V[0]
                st.update(layer=v['layer'], shadow=v['shadow'], alpha_px=v.get('alpha_px'), shadow_px=v.get('shadow_px'),
                          source='the frame folder\'s existing variant (unchanged): ' + (v.get('method') or ''))
                if o.get('note'):
                    st['note'] = o['note']
            elif o.get('code'):        # a colour of the same product made in code from the default layer (0 tokens)
                c = o['code']; cr = json.load(open(f'{WR}/rooms/{C["room"]}/opt/{c}.json'))
                lay_rel = f'layers/{slot}/{prod}.png'; sh_rel = f'shadows/{slot}/{prod}.png'
                os.makedirs(os.path.dirname(f'{folder}/{lay_rel}'), exist_ok=True); os.makedirs(os.path.dirname(f'{folder}/{sh_rel}'), exist_ok=True)
                L = np.asarray(Image.open(f'{WR}/rooms/{C["room"]}/opt/{c}-layer.png').convert('RGBA'))
                S = np.asarray(Image.open(f'{WR}/rooms/{C["room"]}/opt/{c}-shadow.png').convert('RGB'))
                Image.fromarray(L, 'RGBA').save(f'{folder}/{lay_rel}', optimize=True)
                sh_mode = Image.open(r.path(row['shadow'])).mode
                (Image.fromarray(S[..., 0]) if sh_mode == 'L' else Image.fromarray(S)).save(f'{folder}/{sh_rel}', optimize=True)
                ys, xs = np.nonzero(L[..., 3])
                st.update(layer=lay_rel, shadow=sh_rel, alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()),
                          shadow_px=int((S < 255).any(2).sum()), bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
                          source=cr['method'], prompt_record=f'{PDIR}/{C["prefix"]}-{slot}-{prod}.json', rnd2=cr.get('rnd2'),
                          colour=dict(sku_from_lab=cr['sku_from_lab'], sku_to_lab=cr['sku_to_lab'], factors=cr['ratio_linear'], display_lab_default=cr['display_lab_default'], display_lab_new=cr['display_lab_new']))
                if o.get('note'):
                    st['note'] = o['note']
                rec = dict(asset_id=f'{C["prefix"]}-{slot}-{prod}', date=DATE, brief=BRIEF, plan=PLAN, room=C['room'], frame=man.get('frame') or r.fid, slot=slot, product=prod,
                           job=dict(model='code', tokens=0, tool=f'{TN}/recolour_layer.py', record=cr), seed='code (deterministic)',
                           references_policy='supplier photos are references only (their main colours measured in scratch); no supplier pixel is in a layer or a committed file')
                json.dump(rec, open(f'{REPO}/{st["prompt_record"]}', 'w'), indent=1, ensure_ascii=False)
                asset(entries, id=f'{C["prefix"]}-{slot}-{prod}', path=rel(f'{folder}/{lay_rel}'), kind=f'{slot} wheel option layer RGBA (straight alpha), {RL}, colour in code',
                      room=C['room_dir'], style=STYLE, slot=slot, created=DATE, model='code', tokens=0, status=STATUS, prompts=st['prompt_record'])
                asset(entries, id=f'{C["prefix"]}-{slot}-{prod}-shadow', path=rel(f'{folder}/{sh_rel}'), kind=f'{slot} wheel option shadow (the default\'s), {RL}',
                      room=C['room_dir'], style=STYLE, slot=slot, created=DATE, model='code', tokens=0, status=STATUS, prompts=st['prompt_record'])
            else:
                e = o['edit']; m = ED.J(ED.meta_path(e))
                lay_rel = f'layers/{slot}/{prod}.png'; sh_rel = f'shadows/{slot}/{prod}.png'
                os.makedirs(os.path.dirname(f'{folder}/{lay_rel}'), exist_ok=True); os.makedirs(os.path.dirname(f'{folder}/{sh_rel}'), exist_ok=True)
                L = np.asarray(Image.open(f'{WR}/rooms/{C["room"]}/opt/{e}-layer.png').convert('RGBA'))
                S = np.asarray(Image.open(f'{WR}/rooms/{C["room"]}/opt/{e}-shadow.png').convert('RGB'))
                Image.fromarray(L, 'RGBA').save(f'{folder}/{lay_rel}', optimize=True)
                sh_mode = Image.open(r.path(row['shadow'])).mode
                (Image.fromarray(S[..., 0]) if sh_mode == 'L' else Image.fromarray(S)).save(f'{folder}/{sh_rel}', optimize=True)
                ys, xs = np.nonzero(L[..., 3])
                st.update(layer=lay_rel, shadow=sh_rel, alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()),
                          shadow_px=int((S < 255).any(2).sum()), bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
                          source=f'nano-banana-2 2K in-context edit of a {m["crop"][2]-m["crop"][0]} x {m["crop"][3]-m["crop"][1]} crop of the room display composite '
                                 f'(canvas {m["crop"]}, sent x{m["scale"]}), registered and tone-fitted, cut in code ({TN}: edit.py, polycut.py)',
                          prompt_record=f'{PDIR}/{C["prefix"]}-{slot}-{prod}.json', registration=m.get('registration'), rnd2=m['verify']['rnd2'],
                          fidelity_to_edit_core=m['verify']['fidelity_to_edit_core'],
                          pasted={k: m['verify']['pasted'].get(k) for k in ('edge_rows_x1', 'shadow_rows_x1', 'sharp_ratio', 'grain_ratio', 'score', 'fails') if m['verify'].get('pasted')},
                          cut={k: v for k, v in m['cut'].items() if k in ('core_px', 'core_bbox_canvas', 'refit')})
                if o.get('light'):
                    st['light'] = o['light']
                if o.get('note'):
                    st['note'] = o['note']
                rec = dict(asset_id=f'{C["prefix"]}-{slot}-{prod}', date=DATE, brief=BRIEF, plan=PLAN, room=C['room'], frame=man.get('frame') or r.fid, slot=slot, product=prod,
                           job=edits[e], crop=m['crop'], sent_px=m['sent_px'], sent_sha256=m['sha256'], registration=m.get('registration'), cut=m['cut'],
                           seed='not seedable (nano-banana-2): the prompt, the input crop (sha256), the references and the settings are kept',
                           references_policy='supplier photos are references only (var2 fetches the card URL); no supplier pixel is in a layer or a committed file')
                json.dump(rec, open(f'{REPO}/{st["prompt_record"]}', 'w'), indent=1, ensure_ascii=False)
                asset(entries, id=f'{C["prefix"]}-{slot}-{prod}', path=rel(f'{folder}/{lay_rel}'), kind=f'{slot} wheel option layer RGBA (straight alpha), {RL}',
                      room=C['room_dir'], style=STYLE, slot=slot, created=DATE, model='nano-banana-2 2K i2i + code cut', tokens=0, status=STATUS, prompts=st['prompt_record'])
                asset(entries, id=f'{C["prefix"]}-{slot}-{prod}-shadow', path=rel(f'{folder}/{sh_rel}'), kind=f'{slot} wheel option shadow (multiply), {RL}',
                      room=C['room_dir'], style=STYLE, slot=slot, created=DATE, model='code', tokens=0, status=STATUS, prompts=st['prompt_record'])
            sets[prod] = st
        wheels[slot] = dict(slot=slot, z=row['z'], shadow_z=row.get('shadow_z'), default=W['default'], order=[o['product'] for o in W['options']], sets=sets,
                            note=W.get('note'))
        if C.get('minimal') and r.frame_key:
            wheels[slot]['frame'] = r.frame_key
    man['wheels'] = wheels
    for slot, w in wheels.items():
        if slot in man and not isinstance(man[slot], dict):
            raise SystemExit(f'key collision: {slot}')
        man.setdefault(slot, {})
        if isinstance(man[slot], dict):
            man[slot]['wheel'] = w
    man[f'wheels_{RND}'] = dict(date=DATE, brief=BRIEF, plan=PLAN, status=STATUS, previous=os.path.basename(base),
                            how="per slot: `<slot>.wheel` (order, default, sets: layer, shadow; M0-W's cushions.wheel format) and the same under `wheels.<slot>`; "
                                "the defaults are the frame's own rows (unchanged); several wheels compose together (each option changes only its own slot's region, RND2)",
                            lights=C.get('lights_note'), grade=C.get('grade_note'), jobs=C.get('jobs'), qa_sheet=C.get('qa_sheet'), studio=f'{STUDIO}/manifest.json',
                            dropped=C.get('dropped'), notes=C.get('notes'))
    man['id'] = __import__('re').sub(r'-wheels-r\d+$', '', man.get('id') or C['room']) + f'-wheels-{RND}'
    out = os.path.join(os.path.dirname(r.man_path), C['manifest_out'])
    if os.path.exists(out) and C.get('minimal'):
        raise SystemExit(f'{rel(out)} exists: a round writes a new manifest')
    json.dump(man, open(out, 'w'), indent=1, ensure_ascii=False)
    asset(entries, id=f'{C["prefix"]}-manifest', path=rel(out), kind=f"layers manifest with the {RL.replace(' ', '-')} wheels", room=C['room_dir'], style=STYLE, created=DATE,
          model='code', tokens=0, status=STATUS)
    # studio stills
    SMP = f'{REPO}/{C["studio_manifest_out"]}' if C.get('studio_manifest_out') else f'{REPO}/{STUDIO}/manifest.json'
    SM = json.load(open(SMP)) if os.path.exists(SMP) else dict(id=os.path.basename(SMP)[:-5], style=STYLE, created=DATE, brief=BRIEF, status=STATUS,
                                                             note='a round\'s studio rows (variants format), beside the style\'s manifest.json, which is unchanged',
                                                             variants=[], rounds=[])
    have_all = {x.get('png') for x in SM['variants']}
    if C.get('studio_manifest_out') and os.path.exists(f'{REPO}/{STUDIO}/manifest.json'):
        have_all |= {x.get('png') for x in json.load(open(f'{REPO}/{STUDIO}/manifest.json')).get('variants', [])}
    sj = _j(f'{WR}/prompts/studio-jobs.json'); sp = _j(f'{WR}/prompts/studio.json')
    skipped = set()
    for s in C.get('studio', []):
        v = s['variant']
        have_png = have_all | {x.get('png') for x in SM['variants']}
        if f'{STUDIO}/{C["room_dir"]}/{s["slot"]}/{v}.png' in have_png or (s.get('reuse') and any(x.get('png') == s['reuse'] and x.get('room') == C['room_dir'] for x in SM['variants'])):
            print('studio still exists, not redone:', v); skipped.add(v); continue
        if s.get('reuse'):
            SM['variants'].append(dict(variant=v, room=C['room_dir'], slot=s['slot'], default=bool(s.get('default')), products=s['products'],
                                       png=s['reuse'], webp=s['reuse'].replace('.png', '.webp'), shared_with=s.get('shared_with'), note='the same still as its first room (plan 1, rule 5)'))
            continue
        d = f'{REPO}/{STUDIO}/{C["room_dir"]}/{s["slot"]}'
        os.makedirs(d, exist_ok=True)
        if s.get('code_src'):     # FB82: a still recoloured in code from our own still of the same model (no supplier pixel, 0 tokens)
            if os.path.exists(f'{d}/{v}.png'):
                raise SystemExit(f'{rel(d)}/{v}.png exists: new files only')
            im = Image.open(s['code_src']).convert('RGB'); im.save(f'{d}/{v}.png', optimize=True)
            im.resize((512, 512), Image.LANCZOS).save(f'{d}/{v}.webp', quality=90, method=6)
            rec_path = f'{PDIR}/studio-{v}.json'
            json.dump(dict(asset_id=f'wheel-studio-{STYLE}-{v}', variant=v, date=DATE, brief=BRIEF, plan=PLAN,
                           jobs=[dict(model='code', tokens=0, tool='assets/renders/tools/wheel/recolour.py --hex', input=s['source_png'])],
                           seed='code (deterministic)', post=s.get('post'), check=s['check'], supplier_pixel_check=s.get('pix'),
                           references='none: the colours are the card\'s option values (hex); the source is our own studio still of the same model'),
                      open(f'{REPO}/{rec_path}', 'w'), indent=1, ensure_ascii=False)
            SM['variants'].append(dict(variant=v, room=C['room_dir'], slot=s['slot'], default=False, products=s['products'],
                                       png=rel(f'{d}/{v}.png'), webp=rel(f'{d}/{v}.webp'), prompt_record=rec_path, check=s['check'],
                                       post=dict(s.get('post') or {}, supplier_pixel_check=s.get('pix'), round=f'wheels {RND} {DATE}')))
            for ext, kind in (('png', '1024 png'), ('webp', '512 webp')):
                asset(entries, id=f'wheel-studio-{STYLE}-{C["room_dir"]}-{v}' + ('-webp' if ext == 'webp' else ''), path=rel(f'{d}/{v}.{ext}'),
                      kind=f'wheel studio still (FB20/FB29) {kind}, a colour in code of our own still', room=C['room_dir'], style=STYLE, created=DATE, model='code',
                      recipe=rel(SMP), tokens=0, status=STATUS, prompts=rec_path)
            continue
        src = f'{WR}/{s["src"]}'
        shutil.copyfile(src, f'{d}/{v}.png')
        im = Image.open(src).convert('RGB'); im.resize((512, 512), Image.LANCZOS).save(f'{d}/{v}.webp', quality=86, method=6)
        chk = studio_check(src, src.replace('.png', '-mask.png'), f'{WR}/sup/{s["sku_photo"][0]}/{s["sku_photo"][1]:02d}.jpg', s['sku_photo'][2])
        rec_path = f'{PDIR}/studio-{v}.json'
        job = sj[v]
        json.dump(dict(asset_id=f'wm-wheel-studio-{v}', variant=v, date=DATE, brief=BRIEF, jobs=[job], prompt=sp[v], seed=s.get('seed', 'not seedable (flux-2)'),
                       settings=dict(aspect_ratio='1:1', resolution='1K'), post=f'{TN}/studio.py from_matte: one global white balance (the lit backdrop to L* 92 / a* 1 / b* 7; '
                       'lamps: exposure only), the backdrop rebuilt from its own low-pass darker-only (contact shadow, no light rim), the edge un-mixed with the matte, reframed to the FB20 square',
                       references='the card SKU photo (supplier URL, or rehosted on var2); the supplier pixels stay out of the output'),
                  open(f'{REPO}/{rec_path}', 'w'), indent=1, ensure_ascii=False)
        meta = json.load(open(src.replace('.png', '.json'))) if os.path.exists(src.replace('.png', '.json')) else {}
        SM['variants'].append(dict(variant=v, room=C['room_dir'], slot=s['slot'], default=bool(s.get('default')), products=s['products'],
                                   png=rel(f'{d}/{v}.png'), webp=rel(f'{d}/{v}.webp'), prompt_record=rec_path, check=chk,
                                   post=dict(meta, fb29='no halo: backdrop darker-only, edge un-mixed with a background-removal matte (50 tokens)', round=f'wheels {RND} {DATE}')))
        for ext, kind in (('png', '1024 png'), ('webp', '512 webp')):
            asset(entries, id=f'wm-wheel-studio-{C["room_dir"]}-{v}' + ('-webp' if ext == 'webp' else ''), path=rel(f'{d}/{v}.{ext}'), kind=f'wheel studio still (FB20/FB29) {kind}',
                  room=C['room_dir'], style=STYLE, created=DATE, model=s.get('model', 'flux-2 1K i2i + remove-background + code'), recipe=f'{STUDIO}/manifest.json', tokens=0, status=STATUS, prompts=rec_path)
    SM.setdefault('rounds', []).append(dict(round=f'wheels {RND} {DATE}', room=C['room_dir'], brief=BRIEF, added=[s['variant'] for s in C.get('studio', []) if not s.get('reuse') and s['variant'] not in skipped]))
    if not SM['rounds'][-1]['added']:
        SM['rounds'].pop()
    if SM['variants'] or not C.get('studio_manifest_out'):
        tmp = SMP + '.tmp'; json.dump(SM, open(tmp, 'w'), indent=1, ensure_ascii=False); os.replace(tmp, SMP)
    AM = json.load(open(f'{REPO}/assets/manifest.json'))
    have = {a.get('id'): n for n, a in enumerate(AM['assets'])}
    for e in entries:
        if e['id'] in have:
            AM['assets'][have[e['id']]] = e
        else:
            AM['assets'].append(e)
    json.dump(AM, open(f'{REPO}/assets/manifest.json', 'w'), indent=1, ensure_ascii=False)
    print('manifest', rel(out), 'entries', len(entries), 'studio', len(C.get('studio', [])))


if __name__ == '__main__':
    main(sys.argv[1])
