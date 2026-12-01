"""sconce_halo.py <name> '<json>': a halo wall lamp's edit made to the card's size, and its halo light, before the cut.
json: {"lamps": [{"src": [cx, cy, r], "dst": [cx, cy, r]}...], "glow_off": [k], "rho": [r0, r1]}
- the body: a circle snapped to the edit (GrabCut +-3 px), warped from src to dst (the card's diameter, the mount point)
- the halo: the edit's own brightening around the body (screen strength per channel, pre-grade, against the room without the
  slot and without the default lamp's glow), as a radial profile (median over the angles, rho = d / r), drawn again at dst
- writes ret/<name>s-reg.npz (the synthetic registered edit, display space), rooms/<room>/opt/<name>-hmask.png (the body),
  rooms/<room>/opt/<name>-halo.npz (the halo's alpha for the layer) and the record in the meta"""
import sys, json, numpy as np, cv2
from PIL import Image
import os as _o; sys.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))  # this folder's tools
import edit as ED
from polycut import snap
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
name = sys.argv[1]; J = json.loads(sys.argv[2])
m = ED.J(ED.meta_path(name)); x0, y0, x1, y1 = m['crop']
r, pre, disp = ED.room_cache(m['room'])
H, W = pre.shape[:2]
i = r.idx(m['slot'])[0]
goff = set(J.get('glow_off', []))
gl = [None if k in goff else g for k, g in enumerate(r.glow_imgs)]
pre_wo, disp_wo = r.compose(drop=(i,), glow_swap={k: None for k in goff})
E = np.load(f'{ED.WR}/ret/{name}-reg.npz')['w1'].astype(np.float64)
Ep = disp_wo.astype(np.float64).copy(); Ep[y0:y1, x0:x1] = E
Epre = ED.to_pre(r, Ep, glow_imgs=gl)
Bpre = pre_wo.astype(np.float64)
Esyn_pre = Bpre.copy()                           # pre-grade target outside the bodies: the room + the halo
body_w = np.zeros((H, W, 3)); a_w = np.zeros((H, W))
halo = np.zeros((H, W, 3))
yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
rec = []
r0, r1 = J.get('rho', [1.04, 2.6])
for L in J['lamps']:
    (sx, sy, sr), (dx, dy, dr) = L['src'], L['dst']
    poly = [[int(round(sx + (sr + 1) * np.cos(t) - x0)), int(round(sy + (sr + 1) * np.sin(t) - y0))] for t in np.linspace(0, 2 * np.pi, 48, endpoint=False)]
    Ec = np.clip(E, 0, 255).astype(np.uint8)
    mk = snap(Ec, poly).astype(np.float32)
    mf = np.zeros((H, W), np.float32); mf[y0:y1, x0:x1] = mk
    mf = cv2.GaussianBlur(mf, (0, 0), 0.6)
    s = dr / sr
    M = np.float32([[s, 0, dx - s * sx], [0, s, dy - s * sy]])
    prem = np.concatenate([Ep * mf[..., None], mf[..., None]], 2).astype(np.float32)
    wp = cv2.warpAffine(prem, M, (W, H), flags=cv2.INTER_AREA, borderValue=0)
    wp = cv2.GaussianBlur(wp, (0, 0), 0.45)
    wa = np.clip(wp[..., 3], 0, 1)
    body_w = body_w * (1 - wa[..., None]) + wp[..., :3]; a_w = 1 - (1 - a_w) * (1 - wa)
    # the halo profile of the edit around src
    d = np.hypot(xx - sx, yy - sy) / sr
    sel = (d >= r0) & (d <= r1) & (np.abs(xx - sx) < (r1 + 0.2) * sr)
    sel[:y0] = False; sel[y1:] = False; sel[:, :x0] = False; sel[:, x1:] = False
    S = np.clip(1 - (255 - Epre) / np.maximum(255 - Bpre, 1), 0, 1)
    bins = np.linspace(r0, r1, 40)
    prof = []
    for b0, b1 in zip(bins[:-1], bins[1:]):
        q = sel & (d >= b0) & (d < b1)
        prof.append(np.median(S[q], 0) if q.sum() > 20 else np.zeros(3))
    prof = np.array(prof); rc = (bins[:-1] + bins[1:]) / 2
    floor = np.median(prof[-max(4, len(prof) // 4):], 0)          # the far field: the edit's own drift, not the halo
    prof = np.clip(prof - floor, 0, 1)
    prof = np.maximum.accumulate(prof[::-1], 0)[::-1]           # never brighter further out (a monotone halo)
    prof[-1] = 0
    dd = np.hypot(xx - dx, yy - dy) / dr
    hk = np.stack([np.interp(dd, rc, prof[:, k], left=prof[0, k], right=0) for k in range(3)], -1)
    hk[dd < 1.0] = 0
    hk[hk < 0.008] = 0
    halo = 1 - (1 - halo) * (1 - hk)
    rec.append(dict(src=L['src'], dst=L['dst'], scale=round(float(s), 4), matrix_canvas=[[round(float(s), 4), 0, round(float(dx - s * sx), 2)], [0, round(float(s), 4), round(float(dy - s * sy), 2)]],
                    halo_profile_rho=[round(float(v), 3) for v in rc[::4]], halo_profile_red=[round(float(v), 3) for v in prof[::4, 0]], halo_max=[round(float(v), 3) for v in prof.max(0)]))
Esyn_pre = 255 - (255 - Bpre) * (1 - halo)
# the bodies over it, in display space (the edit's own display pixels, warped)
Esyn_disp = ED.apply_grade(np.clip(np.rint(Esyn_pre), 0, 255).astype(np.uint8), r.grade).astype(np.float64)
for k, (g, q) in enumerate(zip(r.glows, gl)):
    if q is None:
        continue
    qq = q.astype(np.float64) / 255.0
    Esyn_disp = Esyn_disp * qq if g['blend'] == 'multiply' else 255 - (255 - Esyn_disp) * (1 - qq)
Esyn_disp = Esyn_disp * (1 - a_w[..., None]) + body_w
np.savez_compressed(f'{ED.WR}/ret/{name}s-reg.npz', w1=Esyn_disp[y0:y1, x0:x1].astype(np.float32))
od = f'{ED.WR}/rooms/{m["room"]}/opt'
Image.fromarray(((a_w > 0.5) * 255).astype(np.uint8)).save(f'{od}/{name}-hmask.png')
np.savez_compressed(f'{od}/{name}-halo.npz', a=halo.max(2).astype(np.float32))
m['halo'] = dict(lamps=rec, rho=[r0, r1], glow_off=sorted(goff), note='the halo is the edit\'s own (radial median), baked into the option layer as light: the site keeps the default lamp\'s lights for every option and drops its glow')
json.dump(m, open(ED.meta_path(name), 'w'), indent=1)
print(json.dumps(rec))
