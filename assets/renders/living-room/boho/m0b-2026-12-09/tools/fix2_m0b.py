"""fix2_m0b.py (stage 5 fix round 2, 0 tokens, no var2): M0B-QA1. Zeroes the alpha of the ungraded table strip (non-fabric pixels) in the v1/v2 runner
layers inside zone x1400-1454,y1186-1226, recomputes the runner shadow inside the same zone, writes *-fix2.png, composes v1..v3 per manifest fix1 vs fix2,
RND2 (nothing changed outside the zone), before/after sheet, manifest-m0b-split-fix2.json, checks-m0b-fix2.json, default frames, owner sheet, git add."""
import os, json, subprocess, sys
sys.path.insert(0, '/usr/lib/python3/dist-packages')
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
REPO = '/home/user/homedesign-app'; R = f'{REPO}/assets/renders/living-room/boho/m0b-2026-12-09'
SP = '/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad/m0-b'; S5 = f'{SP}/s5'
man1 = json.load(open(f'{R}/manifest-m0b-split-fix1.json'))
X0, X1, Y0, Y1 = 1400, 1454, 1186, 1226
fx = lambda p: p.replace('-fix1.png', '.png')[:-4] + '-fix2.png'
base = cv2.imread(f'{R}/{man1["base"]}')
H, W = base.shape[:2]
ZM = np.zeros((H, W), bool); ZM[Y0:Y1 + 1, X0:X1 + 1] = True
# ---- 1. fix the two runner layers (+ shadows)
def rsh(a):   # synthetic runner shadow, as split_fix1_m0b.rsh (without the union taper, ~1 inside the zone)
    mr = (a > 127).astype(np.float32); s = cv2.GaussianBlur(np.roll(mr, (5, 3), (0, 1)), (0, 0), 5) * (1 - mr) * .30
    return s
res = {}; newfile = {}
tgt = [e for e in man1['layers'] if e['slot'] == 'table-runner' and ('macrame' in e['product'] or 'coffee-stripe' in e['product'])]
for e in tgt:
    im = cv2.imread(f'{R}/{e["layer"]}', -1); a = im[..., 3].copy(); L = cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32)
    # fabric = light cream, connected to the runner body (seed left of the zone), closed + dilated so the weave gaps and the roll edge stay
    bright = ((a > 200) & (L > 165)).astype(np.uint8)
    bright = cv2.morphologyEx(bright, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    n, lab = cv2.connectedComponents(bright); seed = lab[1195, 1385]; assert seed > 0, 'no fabric seed'
    fab = cv2.dilate((lab == seed).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    wood = ZM & (a > 0) & ~fab; wood[:1189] = False      # rows above 1189: the jute tuft of the runner end stays
    xs = np.arange(W, dtype=np.float32)[None, :]; ys = np.arange(H, dtype=np.float32)[:, None]
    sm = lambda t: t * t * (3 - 2 * np.clip(t, 0, 1) ) if False else (np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1)))
    rx = sm((xs - X0) / 24.0); ry = 1 - sm((ys - 1210) / 16.0)
    w = np.where(xs >= X0 + 24, 1.0, rx * ry).astype(np.float32); w = np.broadcast_to(w, (H, W)); w = w * wood
    na = np.clip(np.round(a.astype(np.float32) * (1 - w)), 0, 255).astype(np.uint8)
    out = im.copy(); out[..., 3] = na; out[na == 0] = 0
    assert (out[~ZM] == im[~ZM]).all(), 'layer changed outside zone'
    cv2.imwrite(f'{R}/{fx(e["layer"])}', out); newfile[e['layer']] = fx(e['layer'])
    # shadow: delta of the synthetic formula, only inside the zone
    sh = cv2.imread(f'{R}/{e["shadow"]}', -1); d = (rsh(na) - rsh(a)) * 255.0; shn = sh.astype(np.float32) - d * ZM
    shn = np.clip(np.round(shn), 0, 255).astype(np.uint8); shn[~ZM] = sh[~ZM]
    cv2.imwrite(f'{R}/{fx(e["shadow"])}', shn); newfile[e['shadow']] = fx(e['shadow'])
    res[e['product']] = dict(wood_px=int(wood.sum()), alpha_px_before=int((a > 0).sum()), alpha_px_after=int((na > 0).sum()), shadow_px_changed=int((shn != sh).sum()),
                             changed_outside_zone_layer=int((out[~ZM] != im[~ZM]).any(-1).sum()), changed_outside_zone_shadow=int((shn[~ZM] != sh[~ZM]).sum()))
# ---- 2. compose per manifest (z order = list order; shadow multiply, layer over, lights screen x (1 - every alpha))
cache = {}
def ld(p, flag=-1):
    k = (p, flag)
    if k not in cache: cache[k] = cv2.imread(f'{R}/{p}', flag)
    return cache[k]
def compose(man, runner, public, remap):
    o = base.astype(np.float64); keep = np.ones((H, W))
    for e in man['layers']:
        if public and not e['public']: continue
        if e['slot'] == 'table-runner' and e['product'] != runner: continue
        lp = remap.get(e['layer'], e['layer']); g = ld(lp).astype(np.float64); a = g[..., 3:4] / 255
        if 'shadow' in e: o = o * (ld(remap.get(e['shadow'], e['shadow']), 0).astype(np.float64)[..., None] / 255)
        o = g[..., :3] * a + o * (1 - a); keep *= 1 - a[..., 0]
    for l in man['lights']: o = 255 - (255 - o) * (1 - ld(l['light'], 1).astype(np.float64) / 255 * keep[..., None])
    return np.clip(np.round(o), 0, 255).astype(np.uint8)
rp = {e['product']: e['product'] for e in man1['layers'] if e['slot'] == 'table-runner'}
runners = [e['product'] for e in man1['layers'] if e['slot'] == 'table-runner']   # v1 macrame, v2 coffee, v3 linen
cmp = {}; pub0 = {}; pub1 = {}; int1 = {}
for i, r in enumerate(runners, 1):
    pub0[i] = compose(man1, r, True, {}); pub1[i] = compose(man1, r, True, newfile); int1[i] = compose(man1, r, False, newfile)
    old = cv2.imread(f'{S5}/comp-public-r{i}.png')
    dd = np.abs(pub0[i].astype(int) - old.astype(int)).max(); dz = np.abs(pub1[i].astype(int) - pub0[i].astype(int)).max(2)
    Lb = cv2.cvtColor(pub0[i], cv2.COLOR_BGR2GRAY).astype(float); La = cv2.cvtColor(pub1[i], cv2.COLOR_BGR2GRAY).astype(float)
    cmp[f'v{i}'] = dict(repro_fix1_vs_s5_comp_max=int(dd), rnd2_composite_changed_px_outside_zone=int((dz[~ZM] > 0).sum()), changed_px_in_zone=int((dz[ZM] > 0).sum()),
                        zone_lum_mean_before=round(float(Lb[ZM].mean()), 1), zone_lum_mean_after=round(float(La[ZM].mean()), 1))
    if i <= 2:
        wm = np.zeros((H, W), bool); wm[Y0:Y1 + 1, X0:X1 + 1] = (dz[Y0:Y1 + 1, X0:X1 + 1] > 12)
        cmp[f'v{i}'].update(strip_px_lum_before=round(float(Lb[wm].mean()), 1), strip_px_lum_after=round(float(La[wm].mean()), 1), strip_px_count=int(wm.sum()),
                            zone_lum_min_after=round(float(La[ZM].min()), 0), zone_lum_p5_after=round(float(np.percentile(La[ZM], 5)), 0))
for i in (1, 2, 3): cv2.imwrite(f'{SP}/s6/comp-public-r{i}-fix2.png', pub1[i]); cv2.imwrite(f'{SP}/s6/comp-public-r{i}-fix1.png', pub0[i])
# ---- 3. before/after sheet: x1 and x2 crops of the zone, v1 and v2
def cr(im, b, s, t):
    c = im[b[1]:b[3], b[0]:b[2]]; c = cv2.resize(c, None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST if s == 1 else cv2.INTER_LANCZOS4)
    c = c.copy(); cv2.putText(c, t, (6, 20), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 255), 2); return c
rows = []
for i, nm in ((1, 'v1 macrame'), (2, 'v2 coffee')):
    b1 = (1300, 1120, 1560, 1300); b2 = (1360, 1160, 1500, 1250)
    rows.append(np.hstack([cr(pub0[i], b1, 1, f'{nm} x1 before'), cr(pub1[i], b1, 1, 'x1 after'), cr(pub0[i], b2, 2, 'x2 before'), cr(pub1[i], b2, 2, 'x2 after')]))
rows[0] = np.pad(rows[0], ((0, 0), (0, max(0, rows[1].shape[1] - rows[0].shape[1])), (0, 0)), constant_values=255); rows[1] = np.pad(rows[1], ((0, 0), (0, rows[0].shape[1] - rows[1].shape[1]), (0, 0)), constant_values=255)
cv2.imwrite(f'{R}/qa-sheet-m0b-fix2.jpg', np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])
cv2.imwrite(f'{R}/default-frame-m0b-fix2.png', cv2.resize(pub1[1], (1920, 1080), interpolation=cv2.INTER_AREA))
cv2.imwrite(f'{R}/default-frame-m0b-internal-fix2.png', cv2.resize(int1[1], (1920, 1080), interpolation=cv2.INTER_AREA))
# ---- 4. owner sheet, same layout as fix1 (check_fix1_m0b.py), Hebrew by raqm rtl
F = lambda n, b=False: ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{"-Bold" if b else ""}.ttf', n)
rtl = lambda d, xy, t, f, fill: d.text(xy, t, font=f, fill=fill, anchor='ra', direction='rtl', language='he')
def crh(im, b, hh): c = im[b[1]:b[3], b[0]:b[2]]; return cv2.resize(c, (int(hh * c.shape[1] / c.shape[0]), hh), interpolation=cv2.INTER_AREA)
Wd = 1600; top = Image.fromarray(cv2.cvtColor(cv2.resize(pub1[1], (1600, 900), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB))
strip = [Image.fromarray(cv2.cvtColor(crh(pub1[i], (1000, 1000, 1700, 1480), 340), cv2.COLOR_BGR2RGB)) for i in (1, 2, 3)]
Lt = [('הסלון הבוהו: פריים הסיור M0-B, אחרי תיקון 2', F(34, True), (30, 30, 30)),
 ('למכירה: 14 מוצרים ב-11 עמדות (סט הכריות הוא 4)', F(28), (30, 90, 40)),
 ('וילון קנים, זוג מנורות קיר, קישוט קיר, עציץ, כיסוי ספה, ארבע כריות ושמיכה, סל, ראנר, מגש, פמוטים, קערה', F(22), (60, 60, 60)),
 ('עדיין לא למכירה: 1 (התלויה)    בקרוב: 1 (השטיח, ממלא מקום)    בפנימי בלבד: השלישייה', F(26), (140, 70, 20)),
 ('גלגל הדוגמה, ראנר: 3 וריאציות על אותו שולחן נקי (למטה)', F(24), (30, 90, 40)),
 ('תיקון 2: נוקה פס השולחן הכהה שנשאר ליד קצה הראנר, במקרמה ובפס הקפה', F(22), (60, 60, 60)),
 ('השתנה מול fin7: מראה (דלתות משמאל), 24 מ"מ, שטיח בקרוב, בלי פוף ואגרטל', F(22), (60, 60, 60))]
sw = sum(s.width for s in strip) + 40; sx = (Wd - sw) // 2; sh_ = strip[0].height
canvas = Image.new('RGB', (Wd, 900 + 30 + sh_ + 50 + 52 * len(Lt) + 20), (250, 247, 241)); canvas.paste(top, (0, 0)); d = ImageDraw.Draw(canvas); x = sx + sw
for s, cap in zip(strip, ('מקרמה (ברירת המחדל)', 'פס קפה', 'קרמל')):
    x -= s.width; canvas.paste(s, (x, 930)); rtl(d, (x + s.width - 6, 930 + sh_ + 10), cap, F(24), (30, 30, 30)); x -= 20
y = 930 + sh_ + 60
for t, f, c in Lt: rtl(d, (Wd - 40, y), t, f, c); y += 52
canvas.save(f'{R}/owner-sheet-m0b-fix2.jpg', quality=90)
# ---- 5. manifest fix2, checks fix2
man2 = json.loads(json.dumps(man1)); man2['round'] = 'fix2 (2026-12-10): M0B-QA1, runner v1/v2 strip removed'
for e in man2['layers']:
    if e['layer'] in newfile: e['layer'] = newfile[e['layer']]
    if e.get('shadow') in newfile: e['shadow'] = newfile[e['shadow']]
man2['frames'] = dict(public_default='default-frame-m0b-fix2.png', internal_default='default-frame-m0b-internal-fix2.png', owner_sheet='owner-sheet-m0b-fix2.jpg', qa_sheet='qa-sheet-m0b-fix2.jpg')
man2['notes'] = man1['notes'] + ['fix2: M0B-QA1, runner v1/v2 layers: alpha 0 for the non-fabric table strip in x1400-1454,y1186-1226 (soft ramp x1400-1424), shadows recomputed in the zone only; every other file is the fix1 file']
paths = [man2['base'], man2['hero']] + list(man2['frames'].values()) + [e['layer'] for e in man2['layers']] + [e['shadow'] for e in man2['layers'] if 'shadow' in e] + [l['light'] for l in man2['lights']]
miss = [p for p in paths if not os.path.exists(f'{R}/{p}')]; assert not miss, miss
json.dump(man2, open(f'{R}/manifest-m0b-split-fix2.json', 'w'), indent=1)
chk = dict(round='fix2', finding='M0B-QA1', zone=[X0, Y0, X1, Y1], layers=res, composite=cmp, rnd2_changed_px_outside_zone=sum(v['rnd2_composite_changed_px_outside_zone'] for v in cmp.values()) + sum(v['changed_outside_zone_layer'] + v['changed_outside_zone_shadow'] for v in res.values()),
           pix='not required: no new generated pixels (alpha edit only, rgb untouched, no var2 call, 0 spend)', manifest_paths_checked=len(paths), new_files=sorted(newfile.values()))
json.dump(chk, open(f'{R}/checks-m0b-fix2.json', 'w'), indent=1)
new = [f'{R}/{p}' for p in list(newfile.values()) + ['manifest-m0b-split-fix2.json', 'checks-m0b-fix2.json', 'owner-sheet-m0b-fix2.jpg', 'qa-sheet-m0b-fix2.jpg', 'default-frame-m0b-fix2.png', 'default-frame-m0b-internal-fix2.png', 'tools/fix2_m0b.py']]
subprocess.run(['git', '-C', REPO, 'add', '--'] + new, check=True)
print(json.dumps(chk, indent=1))
