"""tourfiles.py: what the site reads, computed from its own configs (REG1, FB133). Read only, stdlib only.

A port of the file selection of site/tools/make-tour-room.ts (the default rows, the wheel options in round order, the
lights, the glows, the pin), make-empty-rooms.ts, make-arrival.ts, make-route.ts, make-styles.ts, make-story.ts and
make-stills.ts. Nothing here draws or builds; it answers "which files of assets/ does the tour point to, and as what".
The port is checked against the tour's own pins (tools/tour/*.pin.json) by `registry.py check`.
"""
from __future__ import annotations

import glob
import json
import os
import posixpath as pp
import re

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.environ.get('HD_REPO') or os.path.dirname(os.path.dirname(HERE))
TOUR = 'site/tools/tour'


def R(p):
    return os.path.join(REPO, p)


_cache = {}


def load(p):
    if p not in _cache:
        with open(R(p), encoding='utf-8') as f:
            _cache[p] = json.load(f)
    return _cache[p]


def fresh(p):
    with open(R(p), encoding='utf-8') as f:
        return json.load(f)


def exists(p):
    return bool(p) and os.path.isfile(R(p))


def join(*a):
    return pp.normpath(pp.join(*a))


def stem(p):
    return pp.splitext(pp.basename(p))[0]


# ------------------------------------------------------------------ a frame with products
SITE_ROOM = {'living-room': 'living', 'entry': 'entry', 'dining': 'kitchen', 'bath': 'bath', 'master': 'master', 'boy': 'boy',
             'girl': 'girl', 'work': 'work'}


def frame_code(camera):
    """the camera's name without its style suffix (D1-J, D2-N, D2-MC -> D1, D2, D2); a living room keeps its hero's name"""
    if not camera:
        return None
    return camera if camera.startswith('M0') else re.sub(r'-(J|N|MC|B|MED)$', '', camera)


def is_spec(w):
    return isinstance(w, dict) and isinstance(w.get('slot'), str) and isinstance(w.get('sets'), dict) and isinstance(w.get('order'), list)


def is_options(w):
    return isinstance(w, dict) and isinstance(w.get('slot'), str) and isinstance(w.get('default'), str) and isinstance(w.get('options'), dict)


def is_list(w):
    return (isinstance(w, dict) and isinstance(w.get('slot'), str) and isinstance(w.get('default'), str)
            and isinstance(w.get('options'), list) and all(isinstance(o, dict) and isinstance(o.get('set'), str) for o in w['options']))


def from_options(w):
    o = w['options']
    r = dict(slot=w['slot'], default=w['default'], order=[w['default']] + [k for k in o if k != w['default']],
             sets={k: dict(v, by_product=True) for k, v in o.items() if isinstance(v, dict)})
    if w.get('frame'):
        r['frame'] = w['frame']
    return r


def from_list(w):
    key = lambda k: k if k.startswith('set-') else 'set-' + k  # noqa: E731
    d = key(w['default'])
    r = dict(slot=w['slot'], default=d, order=[d] + [key(o['set']) for o in w['options'] if key(o['set']) != d],
             sets={key(o['set']): dict(layer=o['layer'], shadow=o['shadow'], products=[{'card_id': p.split(' ')[0]} for p in o.get('products') or []])
                   for o in w['options']})
    if w.get('frame'):
        r['frame'] = w['frame']
    return r


def wheel_specs(mm, frame):
    out = [v['wheel'] for v in mm.values() if isinstance(v, dict) and is_spec(v.get('wheel'))]
    if is_list(mm):
        out.append(from_list(mm))
    more = mm.get('wheels')
    for w in (more if isinstance(more, list) else list(more.values()) if isinstance(more, dict) else []):
        if is_spec(w):
            out.append(w)
        elif is_options(w):
            out.append(from_options(w))
    return [w for w in out if w.get('frame') in (None, frame)]


def rows_of(v):
    rows = v.get('rows') or ([{'layer': v['layer'], 'shadow': v.get('shadow')}] if v.get('layer') else [])
    return [dict(layer=r['layer'], shadow=r.get('shadow')) for r in rows if isinstance(r.get('layer'), str)]


def by_product(xs):
    out = {}
    for x in xs:
        o = out.setdefault(x['product'], dict(product=x['product'], rows=[], card=x.get('card')))
        o['rows'].append(dict(layer=x['layer'], shadow=x.get('shadow')))
    return list(out.values())


def excludes():
    return load('site/tools/studio-exclude.json')['exclude']


def frame(cfg_path, tour_style):
    """one tools/tour/<frame>.<style>.json: its slots, their options (the default first) and every file it reads"""
    c = load(cfg_path)
    d = c['layers'].rstrip('/')
    man = join(d, c['manifest'])
    m_all = json.loads(json.dumps(load(man)))
    m = dict(m_all, **m_all['frames'][c['manifest_frame']]) if c.get('manifest_frame') else m_all
    split = 'light' not in m_all and isinstance(m_all.get('lights'), list)
    m['layers'] = [dict(x) for x in m.get('layers') or []]
    fid = c.get('frame_id')
    if split:
        li = []
        for x in m_all['lights']:
            if x.get('frame') or not fid:
                li.append(x)
            elif any(l.get('product') == x.get('product') and l.get('frame') == fid for l in m['layers']):
                li.append(dict(x, frame=fid))
        m['light'] = li
        for l in list(m['layers']):
            for k, f in (l.get('options') or {}).items():
                if k != l.get('default_option'):
                    m['layers'].append(dict(slot=l['slot'], product=f"{l['product']}-{k}", z=l.get('z'), layer=f, shadow=l.get('shadow'),
                                            frame=l.get('frame'), default=False))
    light = m.get('light') or []
    light = light if isinstance(light, list) else [light]
    for slot, product in (c.get('wheel_rows') or {}).items():
        for l in m['layers']:
            if l['slot'] == slot and (not fid or l.get('frame') == fid) and l['product'] != product:
                l['default'] = False
    hidden_rows = []
    for h in c.get('hide') or []:
        hidden_rows += [l for l in m['layers'] if l['slot'] == h]
        m['layers'] = [l for l in m['layers'] if l['slot'] != h]
        light = [x for x in light if x.get('slot') != h]
    slots = {k: v for k, v in c['slots'].items() if k not in (c.get('hide') or [])}
    in_frame = lambda x: (not fid or x.get('frame') == fid) and not x.get('retired')  # noqa: E731
    layers = [l for l in m['layers'] if in_frame(l) and l.get('default') is not False]
    layers.sort(key=lambda l: (l.get('z') or 0, l.get('sub') or 0))
    pieces = {}
    for l in layers:
        hits = [k for k, s in slots.items() if (s.get('of') or k) == l['slot'] and (not s.get('product') or s['product'] == l['product'])]
        pieces.setdefault(hits[0] if hits else l['slot'], []).append(l)
    group = c.get('group') or c['room']
    scope = group if c['style'] == tour_style else f"{c['style']}:{group}"
    off = {x['option'] for x in excludes() if x.get('option')}
    fkey = fid or c.get('camera')
    wfiles = []
    for f in ([c['wheel_manifest']] if c.get('wheel_manifest') else []) + (c.get('wheel_manifests') or []):
        if f not in wfiles:
            wfiles.append(f)
    vc = c.get('variant_cards') or {}

    def extras(mm, ms, tid, src):
        def card_of(product, card=None):
            return vc.get(product) or (stem(card) if card else (slots.get(tid) or {}).get('card'))
        out = []
        for o in by_product([x for x in mm.get('layers') or [] if in_frame(x) and x.get('default') is False and x['slot'] == ms]):
            out.append(dict(o, card=card_of(o['product'], o['card'])))
        va = mm.get('variants')
        for o in by_product([x for x in (va if isinstance(va, list) else []) if isinstance(x, dict) and in_frame(x) and x.get('slot') == ms and not x.get('default') and x.get('layer')]):
            out.append(dict(o, card=card_of(o['product'], o['card'])))
        for w in [w for w in wheel_specs(mm, fkey) if w['slot'] == ms]:
            for k in [k for k in w['order'] if k != w['default']]:
                v = w['sets'].get(k) or {}
                if v.get('by_product'):
                    out.append(dict(product=k, rows=rows_of(v), card=vc.get(k) or k))
                    continue
                ps = v.get('products') or ([{'card_id': stem(v['card']) if v.get('card') else v['product']}] if v.get('card') or v.get('product') else [])
                one = ps[0].get('card_id') if len(ps) == 1 else None
                product = k if one or k.startswith('set-') else 'set-' + k
                out.append(dict(product=product, rows=rows_of(v), card=vc.get(k) or (vc.get(one) if one else None) or one or card_of(product),
                                cards=[p.get('card_id') for p in ps]))
        for o in out:
            o['src'] = src
        return [o for o in out if o['rows']]

    res_slots, unused = {}, []
    key = lambda rows: ';'.join(f"{r['layer']}|{r['shadow']}" for r in rows)  # noqa: E731
    all_opts = {}
    for tid, ps in pieces.items():
        ms = (slots.get(tid) or {}).get('of') or tid
        # the wheel's own default set may name several cards (a cushion set)
        dcards = None
        for mm in [m] + [load(join(d, f)) for f in wfiles]:
            for w in wheel_specs(mm, fkey):
                if w['slot'] == ms and len((w['sets'].get(w['default']) or {}).get('products') or []) > 1:
                    dcards = [p.get('card_id') for p in w['sets'][w['default']]['products']]
        default = dict(product=ps[0]['product'], rows=[dict(layer=l['layer'], shadow=l.get('shadow')) for l in ps], card=(slots.get(tid) or {}).get('card'),
                       src=c['manifest'], z=ps[0].get('z'), shadow_z=ps[0].get('shadow_z'), bbox=[l.get('bbox_px') for l in ps], cards=dcards)
        seen, prods, opts = {key(default['rows'])}, {default['product']}, [default]
        for o in extras(m, ms, tid, c['manifest']) + [x for f in wfiles for x in extras(load(join(d, f)), ms, tid, f)]:
            k = key(o['rows'])
            if k in seen:
                continue
            if o['product'] in prods:
                unused.append(dict(o, slot=tid, why='kept earlier'))
                continue
            seen.add(k)
            prods.add(o['product'])
            if f"{scope}/{ms}/{o['product']}" in off:
                unused.append(dict(o, slot=tid, why='excluded'))
                continue
            opts.append(o)
        all_opts[tid] = opts
    wheels = c['wheels'] if c.get('wheels') is not None else [k for k, v in all_opts.items() if len(v) > 1]
    for tid, opts in all_opts.items():
        if tid not in wheels and len(opts) > 1:
            unused += [dict(o, slot=tid, why='not in the config wheels') for o in opts[1:]]
            opts = opts[:1]
        res_slots[tid] = opts
    files = {}

    def add(p, role, base=d):
        if p:
            q = join(base, p)
            files.setdefault(q, role)
            return q
        return None

    def light_file(f):
        return f if exists(join(d, f)) else re.sub(rf"^({c['style']}/)?{re.escape(pp.basename(d))}/", '', f)

    out_slots = {}
    for tid, opts in res_slots.items():
        s = slots.get(tid) or {}
        out_slots[tid] = dict(of=s.get('of') or tid, card=s.get('card'), kind=s.get('kind'), fixed=bool(s.get('fixed')), sale=s.get('sale'),
                              name_he=s.get('name_he'), options=[])
        for o in opts:
            rows = [dict(layer=add(r['layer'], 'layer'), shadow=add(r['shadow'], 'shadow')) for r in o['rows']]
            out_slots[tid]['options'].append(dict(product=(c.get('variants') or {}).get(o['product'], o['product']), raw=o['product'], card=o.get('card'),
                                                  cards=o.get('cards'), rows=rows, manifest=join(d, o['src']), z=o.get('z'), shadow_z=o.get('shadow_z'),
                                                  bbox=o.get('bbox')))
    for tid in c.get('prints') or []:  # a print is the one its manifest draws (make-tour-room.ts, MOCK12)
        mc = (pieces.get(tid) or [{}])[0].get('card')
        if mc and tid in out_slots and out_slots[tid]['options']:
            out_slots[tid]['card'] = out_slots[tid]['options'][0]['card'] = stem(mc)
    pw = c.get('print_wheel')
    if pw and pw['slot'] in out_slots:  # FB67: the page's options are the listing's art set in code in the frame's quads
        drop = load(f'{TOUR}/print-art.json')['drop']
        o0 = out_slots[pw['slot']]['options'][0]
        out_slots[pw['slot']]['painted'] = o0['card'] or o0['product']
        out_slots[pw['slot']]['options'] = [
            dict(o0, product=f"print:{o['card']}:{'.'.join(o['designs'])}", raw=o0['raw'], card=o['card'], print_code=True)
            for o in pw['options'] if not any(f"{o['card']}:{x}" in drop for x in o['designs'])]
    lights = []
    first = {l['product']: tid for tid, ps in pieces.items() for l in ps}
    for x in [x for x in light if in_frame(x)]:
        f = x.get('file') or x.get('light')
        if not f:
            continue
        q = add(light_file(f), 'light')
        lam = (x.get('lamps') or [None])[0]
        lam = re.sub(r'-(east|west)$', '', lam) if isinstance(lam, str) else None
        named = x.get('slot') or first.get(x.get('product')) or lam or (c.get('light_slots') or {}).get(pp.basename(f))
        lights.append(dict(file=q, slot=named if named in out_slots else first.get(named)))
    glows = []
    if (c.get('gate') or {}).get('kind') == 'fb16':
        f16 = ((m.get('fb16') or {}).get('frames') or {}).get(c.get('fb16_frame') or fid or c.get('camera')) or {}
        for g in f16.get('glows') or []:
            q = add(g['file'], 'glow', pp.dirname(man))
            glows.append(dict(file=q, slot=g.get('slot')))
    for k, role in (('plate', 'plate'), ('empty_plate', 'plate'), ('still', 'room-still'), ('truth', 'gate'), ('public_truth', 'gate')):
        add(c.get(k) or ('plate.png' if k == 'plate' else None), role)
    files.setdefault(man, 'manifest')
    for f in wfiles:
        files.setdefault(join(d, f), 'manifest')
    depth = (c.get('depth') or {}).get('file')
    if depth:
        files.setdefault(depth, 'depth')
    note = c.get('note') or ''
    return dict(cfg=cfg_path, key=c['room'] if c['style'] == tour_style else f"{c['room']}--{c['style']}", style=c['style'], room=SITE_ROOM.get(group, group),
                frame=frame_code(c.get('camera')), camera=c.get('camera'), dir=d, manifest=man, wheel_manifests=[join(d, f) for f in wfiles],
                plate=join(d, c.get('plate') or 'plate.png'), empty_plate=join(d, c['empty_plate']) if c.get('empty_plate') else None,
                base=join(d, c['truth']) if c.get('truth') else None, depth=depth, pin=('site/' + c['pin']) if c.get('pin') else None,
                canvas=c.get('canvas') or m.get('canvas'), slots=out_slots, lights=lights, glows=glows, files=files, hide=c.get('hide') or [],
                hidden=[dict(slot=l['slot'], product=l['product'], rows=[dict(layer=join(d, l['layer']), shadow=join(d, l['shadow']) if l.get('shadow') else None)])
                        for l in hidden_rows if in_frame(l)],
                unused=[dict(slot=u['slot'], product=u['product'], why=u['why'], manifest=join(d, u['src']),
                             rows=[dict(layer=join(d, r['layer']), shadow=join(d, r['shadow']) if r['shadow'] else None) for r in u['rows']]) for u in unused],
                note=note, status=str(m_all.get('status') or ''))


def frames():
    """every live frame with products; the frame of the rollback config is marked"""
    fr = load(f'{TOUR}/frames.json')
    rollback = {'living-room.warm-modern.json'} if fr['living_room'] != 'living-room' else {'living-room-m0w.warm-modern.json'}
    out = []
    for p in sorted(glob.glob(R(f'{TOUR}/*.json'))):
        n = os.path.basename(p)
        c = load(f'{TOUR}/{n}')
        if not (isinstance(c, dict) and c.get('layers') and isinstance(c.get('slots'), dict) and c.get('manifest')):
            continue
        if n in rollback:
            continue
        out.append(frame(f'{TOUR}/{n}', fr['style']))
    return out


def pin_files(pin):
    return load(pin)['files']


# ------------------------------------------------------------------ the rest of what the site reads
def rollback_files():
    """the pinned rollback of the warm-modern living room (frames.json living_room picks the other config today)"""
    out = {}
    fr = load(f'{TOUR}/frames.json')
    if fr['living_room'] != 'living-room':
        for p in ('living-room-phase2.pin.json',):
            if exists(f'{TOUR}/{p}'):
                for f in pin_files(f'{TOUR}/{p}'):
                    out[f] = f'{TOUR}/{p}'
    c = load(f'{TOUR}/living-room.warm-modern.json')
    for f in re.findall(r'assets/[\w./@+-]+\.\w+', json.dumps(c)):
        if exists(f):
            out.setdefault(f, f'{TOUR}/living-room.warm-modern.json')
    return out


def empty_rooms():
    cfg = load(f'{TOUR}/empty-rooms.json')
    base = pp.dirname(cfg['plates'])
    out = []
    for p in load(cfg['plates'])['frames']:
        rm = cfg['rooms'][p['room']]
        f = rm['frames'][p['frame']]
        key = f"{f['key']}--{p['style']}"
        out.append(dict(style=p['style'], room=SITE_ROOM.get(rm['group'], rm['group']), frame=p['frame'], key=key, camera=f['camera'], file=join(base, p['file']),
                        source=p['source'], approval=p['approval'], name_he=f.get('frame_he'),
                        state='kept' if key in cfg['keep'] else 'products' if key in (cfg.get('products') or []) else 'empty'))
    return out


def cameras():
    return {k: v for k, v in load(f'{TOUR}/empty-rooms.json')['cameras'].items() if isinstance(v, dict)}


def _dir(d):
    return sorted(pp.join(d, f) for f in os.listdir(R(d)) if os.path.isfile(R(pp.join(d, f)))) if os.path.isdir(R(d)) else []


def clips():
    """the arrival walk and the route legs: [{id, kind, from, to, dir, live, files:{path: role}, cfg}]"""
    out = []
    a = load(f'{TOUR}/arrival.json')
    for k, w in a['walks'].items():
        s, fs = w['source'], {}
        if s['kind'] == 'frames':
            fs[pp.join(s['dir'], 'manifest.json')] = 'manifest'
            if k == a['walk']:
                for sub in (s['variant'], '1080'):
                    for f in _dir(pp.join(s['dir'], sub)):
                        fs[f] = 'sequence'
        else:
            for x in ('clip', 'first', 'last'):
                fs[s[x]] = 'clip' if x == 'clip' else 'clip-end'
        if (w.get('end') or {}).get('still'):
            fs.setdefault(w['end']['still'], 'clip-end')
        out.append(dict(id='arrival' if k == a['walk'] else f'arrival:{k}', kind='arrival', style='warm-modern', live=k == a['walk'], cfg=f'{TOUR}/arrival.json',
                        ends=['entry/D0', 'entry/HT', 'entry/HDx', 'living/M0-W'], dir=s.get('dir') or s.get('clip'), files={f: r for f, r in fs.items() if exists(f)}))
    out[-1]['files'] if out else None
    live = next(c for c in out if c['live'])
    live['files'][a['hall']] = 'room-still'
    d0 = re.search(r"D0_SRC = '([^']+)'", open(R('site/tools/make-arrival.ts'), encoding='utf-8').read())
    if d0:
        live['files'][d0.group(1)] = 'room-still'
    r = load(f'{TOUR}/route.json')
    fr = load(f'{TOUR}/frames.json')
    st = {'living-room': 'living/M0-W'}
    for x in fr['rooms']:
        cams = [frame_code(load(f"{TOUR}/{f}.{fr['style']}.json").get('camera')) for f in x['frames']]
        st[x['id']] = f"{SITE_ROOM[x['id']]}/{cams[0]}"
        st[x['id'] + ':last'] = f"{SITE_ROOM[x['id']]}/{cams[-1]}"
    for leg, d in r['legs'].items():
        a_, b_ = leg.split('>')
        fs = {}
        if d:
            fs[pp.join(d, 'manifest.json')] = 'manifest'
            for sub in ('1920', '1080'):
                for f in _dir(pp.join(d, sub)):
                    fs[f] = 'sequence'
        ends = [st[a_], st[b_]]
        if st.get(a_ + ':last') and st[a_ + ':last'] != st[a_]:
            ends.append(st[a_ + ':last'])
        out.append(dict(id=leg, kind='route', style=fr['style'], live=bool(d), cfg=f'{TOUR}/route.json', ends=ends, dir=d, files={f: x for f, x in fs.items() if exists(f)}))
    return out


def story_files():
    """data/story/story.json and styles.json: the magazine gates (shown) and the other sources of the story builder"""
    out = {}

    def walk(o, k=None, under=''):
        if isinstance(o, dict):
            for a, b in o.items():
                walk(b, a, under + '/' + str(a))
        elif isinstance(o, list):
            for b in o:
                walk(b, k, under)
        elif isinstance(o, str) and re.match(r'assets/[\w./@+-]+\.\w+$', o) and exists(o):
            out.setdefault(o, 'gate-frame' if '/frames' in under and '/tool_draft' not in under else 'story-source')
    walk(load('data/story/story.json'))
    for l in (load(f'{TOUR}/styles.json').get('extra_frames') or {}).values():
        for x in l:
            if exists(x['file']):
                out.setdefault(x['file'], 'gate-frame')
    return out


# ------------------------------------------------------------------ the studio stills
STILL_SETS = [  # the order in which make-stills.ts lets one set stand over another, latest first
    'assets/renders/fb123-post-r2-2026-12-19', 'assets/renders/fb123-post-2026-12-19', 'assets/renders/fb122-post-fade-2026-12-19',
    'assets/renders/fb122-post-retakes-2026-12-19', 'assets/renders/fb122-post-2026-12-18']


def job_stills():
    """still job id -> {webp, set, raw, card, ok, use, why, all:[(set, webp)]}: the file the site takes for that id (make-stills.ts)"""
    out = {}
    for d in STILL_SETS:
        for k, x in load(f'{d}/index.json')['items'].items():
            r = out.setdefault(k, dict(webp=None, ok=None, set=None, all=[], card=x.get('card_id')))
            w = join(d, x['webp']) if x.get('webp') else None
            if w and exists(w):
                r['all'].append(w)
            if r['ok'] is not None:
                continue
            use = x.get('use')
            if use == 'old':  # the earlier post stands
                continue
            ok = x.get('ok') is not False and use != 'none' and bool(w) and exists(w)
            r.update(ok=ok, set=d, webp=w if ok else None, raw=x.get('src') or x.get('raw'), option=x.get('option'),
                     why=None if ok else (x.get('why') or x.get('decision') or 'not ok'))
    return out


def studio_rows(style):
    """the still rows a style's rooms read from assets/renders/wheel-studio: [(row, manifest)], the style's own first"""
    ex = {x['still'] for x in excludes() if x.get('still')}
    exf = {x['file'] for x in excludes() if x.get('file')}
    rounds = load('site/tools/studio-rounds.json')['rounds']
    tour = load(f'{TOUR}/frames.json')['style']
    out = []
    for st in ([style] if style == tour else [style, tour]):
        for f in ['manifest.json'] + rounds.get(st, []):
            p = f'assets/renders/wheel-studio/{st}/{f}'
            if not exists(p):
                continue
            j = load(p)
            if j.get('variants'):
                for r in j['variants']:
                    if f"{r['room']}/{r['slot']}/{r['variant']}" not in ex and r['webp'] not in exf:
                        out.append((r, p))
            elif st == style:
                for product, x in (j.get('stills') or {}).items():
                    w = join(pp.dirname(p), x['file'])
                    if x.get('pass') is True and w not in exf:
                        out.append((dict(variant=product, room=None, slot=None, webp=w, products=[dict(card_id=product, sku=None)]), p))
    return out


def base_sku(s):
    return re.sub(r'\s*x\s*\d+\s*$', '', s or '', flags=re.I).strip()


def studio_for(rows, group, slot, product, card, same_card_n, skus, ids=None):
    """studioFor() of make-tour-room.ts: the very variant (the latest of the same card and SKU), else the one still of this
    room, slot and card, else the same SKU shot for another room. `skus`: the option's SKUs (its own card's); `ids`: the card's
    id and its file's name (a card file may be named by the supplier's number)"""
    ids = ids or {card}
    ex = [r for r, _ in rows if r['variant'] == product]
    hit = next((r for r in ex if r['room'] == group and r['slot'] == slot), ex[0] if ex else None)
    if hit:
        if len(hit['products']) == 1:
            p = hit['products'][0]
            newer = [r for r, _ in rows if r['room'] == hit['room'] and r['slot'] == hit['slot'] and len(r['products']) == 1
                     and r['products'][0].get('card_id') == p.get('card_id') and r['products'][0].get('sku') == p.get('sku')]
            return newer[-1] if newer else hit
        return hit
    if not card:
        return None
    rs = [r for r, _ in rows if r['room'] in (group, None) and r['slot'] in (slot, None) and len(r['products']) == 1 and r['products'][0].get('card_id') in ids]
    if same_card_n == 1 and len(rs) == 1:
        return rs[0]
    same = [r for r, _ in rows if len(r['products']) == 1 and base_sku(r['products'][0].get('sku')) and base_sku(r['products'][0].get('sku')) in skus
            and (r['products'][0].get('card_id') in ids or not re.search(r'\sx\s*\d|\+', r['products'][0].get('sku') or ''))]
    return same[-1] if same else None
