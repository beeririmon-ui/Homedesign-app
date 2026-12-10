"""MOCK24 (2026-12-10, FB67): the print wheel's geometry and light, from a frame layer of a render folder — no render.

The owner (FB67): prints are public, with a wheel of more prints in every frame, "rendered in code, by homography, with
almost no tokens". A frame whose print area the render left blank (M0-MED, M0-MC, M0-N, M0-J) holds, per panel, the
inner quad the print fills and the light that falls on it. The page draws each print option's artwork warped into the
quad (WebGL, web/src/tour/gl.ts) and multiplied by that light.

  detect  python3.12 -I tools/tour/print_quads.py detect <layer.png> [--panels 3] [--window]
          the inner quad of each panel (4 corners, frame pixels, TL TR BR BL), left to right, and how clean its interior
          is; `--window`: a frame with a mat, whose print fills the mat's window, not the whole inside. Prints JSON; the
          quads go into the tour file (`print_wheel.quads`) after a look at one sheet (EFF2), never straight from here.
  shade   python3.12 -I tools/tour/print_quads.py shade <layer.png> <quads.json> <out.png> [--ref mat|self]
          the light map of the quads: the layer's own pixels over the quads' box (with a margin), inpainted where the
          layer is not drawn (an occluder in front), and scaled so that white paper reads as white paper under that
          light: by the mat around the window (`mat`, a frame with a mat) or by the paper itself (`self`). Prints JSON
          {box, gain, clean[]}; writes out.png (RGB, the box's size).
  clean   python3.12 -I tools/tour/print_quads.py clean <layer.png> [--panels n]
          only the cleanliness of the largest interiors of a frame layer (a rendered print is not clean: it is listed,
          never rendered over)

  strip   python3.12 -I tools/tour/print_quads.py strip <out.png> --aspect <w/h> --h <px> <art1> [<art2> …]
          an option's artwork, one panel a print, side by side on the studio's cream (8 px apart): each print cut out of
          its seller's picture (the box of what is not the white field round it, 2.5% in from its edge, so neither the
          field nor the print's own shadow is kept), then cut to the size's shape about its centre. Prints JSON
          {w, h, panels: [[x, y, w, h], …]}. The page warps each panel into its quad; the wheel shows the strip.

The cleanliness of an interior: the standard deviation of L* (0-100) once its light (a blur of 6 px) is taken out, in
the interior shrunk by 8%. Blank paper is under 2.5, a textured blank under 4, a print far over.
"""
import json
import sys

import cv2
import numpy as np
from PIL import Image

CLEAN_MAX = 4.0


def load(p):
    a = np.asarray(Image.open(p).convert("RGBA"))
    return a[..., :3].copy(), a[..., 3].copy()


def lab_l(rgb):
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)[..., 0].astype(np.float32) * 100 / 255


def order(pts):
    """four points as TL, TR, BR, BL"""
    pts = np.asarray(pts, np.float64)
    s, d = pts.sum(1), pts[:, 0] - pts[:, 1]
    return np.array([pts[np.argmin(s)], pts[np.argmax(d)], pts[np.argmax(s)], pts[np.argmin(d)]])


def quad_of(mask):
    """the quad of a component: its hull simplified to four corners"""
    cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    hull = cv2.convexHull(max(cs, key=cv2.contourArea))
    per = cv2.arcLength(hull, True)
    for f in np.linspace(0.005, 0.08, 60):
        ap = cv2.approxPolyDP(hull, f * per, True)
        if len(ap) == 4:
            return order(ap[:, 0, :])
    r = cv2.minAreaRect(hull)
    return order(cv2.boxPoints(r))


def rect_h(q, w, h):
    """the homography from the quad to a w x h rectangle"""
    return cv2.getPerspectiveTransform(np.float32(q), np.float32([[0, 0], [w, 0], [w, h], [0, h]]))


def interiors(rgb, a, panels):
    """the bright, flat insides of the frames: the largest components of the layer's light pixels"""
    L = lab_l(rgb)
    inside = a > 250
    v = L[inside]
    thr, _ = cv2.threshold(np.clip(v, 0, 100).astype(np.uint8).reshape(-1, 1), 0, 100, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    m = (inside & (L > thr)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m)
    big = sorted(range(1, n), key=lambda i: -st[i, 4])[:panels]
    comps = [(lb == i) for i in big]
    # fill holes (a dark speck inside a blank)
    out = []
    for c in comps:
        f = c.astype(np.uint8)
        cs, _ = cv2.findContours(f, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(f, cs, -1, 1, -1)
        out.append(f.astype(bool))
    out.sort(key=lambda c: np.nonzero(c)[1].mean())
    return out


def window(rgb, q):
    """the mat's window inside an interior quad: the strongest step of light in from each side (5-40% of the way)"""
    w, h = 400, int(400 * np.linalg.norm(q[3] - q[0]) / max(1e-6, np.linalg.norm(q[1] - q[0])))
    H = rect_h(q, w, h)
    r = cv2.warpPerspective(rgb, H, (w, h), flags=cv2.INTER_AREA)
    L = cv2.GaussianBlur(lab_l(r), (0, 0), 1.2)
    gx = np.abs(np.diff(L, axis=1))[int(h * 0.3) : int(h * 0.7)].mean(0)
    gy = np.abs(np.diff(L, axis=0))[:, int(w * 0.3) : int(w * 0.7)].mean(1)

    def peak(g, n, lo, hi):
        i0, i1 = int(n * lo), int(n * hi)
        return i0 + int(np.argmax(g[i0:i1])) + 0.5

    x0, x1 = peak(gx, w, 0.05, 0.40), peak(gx, w, 0.60, 0.95)
    y0, y1 = peak(gy, h, 0.05, 0.40), peak(gy, h, 0.60, 0.95)
    inv = np.linalg.inv(H)
    pts = cv2.perspectiveTransform(np.float32([[[x0, y0], [x1, y0], [x1, y1], [x0, y1]]]), inv)[0]
    return order(pts)


def cleanliness(rgb, q):
    w = 300
    h = int(w * np.linalg.norm(q[3] - q[0]) / max(1e-6, np.linalg.norm(q[1] - q[0])))
    r = cv2.warpPerspective(rgb, rect_h(q, w, h), (w, h), flags=cv2.INTER_AREA)
    L = lab_l(r)
    m = int(0.08 * min(w, h))
    L = L[m : h - m, m : w - m]
    hp = L - cv2.GaussianBlur(L, (0, 0), 6)
    return round(float(hp.std()), 2)


def detect(layer, panels, win):
    rgb, a = load(layer)
    out = []
    for c in interiors(rgb, a, panels):
        q = quad_of(c)
        qq = window(rgb, q) if win else q
        # a pixel in from the moulding's edge: never the frame's own rim
        ctr = qq.mean(0)
        qq = ctr + (qq - ctr) * (1 - 1.5 / max(8.0, np.linalg.norm(qq[1] - qq[0])))
        out.append({"quad": [[round(float(x), 1), round(float(y), 1)] for x, y in qq], "outer": [[round(float(x), 1), round(float(y), 1)] for x, y in q], "clean": cleanliness(rgb, qq)})
    return out


def shade(layer, quads, out, ref):
    rgb, a = load(layer)
    Hh, Ww = a.shape
    pts = np.array([p for q in quads for p in q], np.float64)
    x0, y0 = np.floor(pts.min(0)).astype(int) - 4
    x1, y1 = np.ceil(pts.max(0)).astype(int) + 4
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(Ww, x1), min(Hh, y1)
    crop = rgb[y0:y1, x0:x1].astype(np.float32)
    drawn = a[y0:y1, x0:x1] > 250
    inq = np.zeros(drawn.shape, np.uint8)
    for q in quads:
        cv2.fillConvexPoly(inq, np.int32(np.round(np.array(q) - [x0, y0])), 1)
    # where an occluder hides the frame, the light around it (the paper's own, inpainted)
    hole = ((inq > 0) & ~drawn).astype(np.uint8)
    paper = crop.copy()
    if hole.any():
        paper = cv2.inpaint(np.clip(crop, 0, 255).astype(np.uint8), hole, 9, cv2.INPAINT_TELEA).astype(np.float32)
    paper = cv2.GaussianBlur(paper, (0, 0), 1.0)
    # white paper under this light: the mat beside the window, or the paper itself
    inside = (inq > 0) & drawn
    med = np.median(paper[inside], 0)
    if ref == "mat":
        ring = np.zeros(drawn.shape, np.uint8)
        for q in quads:
            q = np.array(q, np.float64)
            c = q.mean(0)
            cv2.fillConvexPoly(ring, np.int32(np.round(c + (q - c) * 1.18 - [x0, y0])), 1)
        ring = (ring > 0) & (inq == 0) & drawn
        white = np.median(paper[ring], 0) if ring.sum() > 50 else med
    else:
        white = med
    gain = np.clip(white / np.maximum(med, 1), 0.8, 1.6)
    sh = np.clip(paper * gain, 0, 255)
    Image.fromarray(np.rint(sh).astype(np.uint8)).save(out, optimize=True)
    return {
        "box": [int(x0), int(y0), int(x1), int(y1)],
        "gain": [round(float(g), 3) for g in gain],
        "hidden_px": int(hole.sum()),
        "clean": [cleanliness(rgb, np.array(q, np.float64)) for q in quads],
    }


CREAM = (243, 238, 230)
GAP = 8


def art_panel(path, aspect, ph):
    im = Image.open(path).convert("RGB")
    rgb = np.asarray(im)
    m = (255 - rgb.astype(np.int16)).max(-1) > 10
    cols = np.nonzero(m.mean(0) > 0.01)[0]
    rows = np.nonzero(m.mean(1) > 0.01)[0]
    x0, x1 = (cols[0], cols[-1] + 1) if len(cols) else (0, rgb.shape[1])
    y0, y1 = (rows[0], rows[-1] + 1) if len(rows) else (0, rgb.shape[0])
    tx, ty = int(round((x1 - x0) * 0.025)), int(round((y1 - y0) * 0.025))
    x0, x1, y0, y1 = x0 + tx, x1 - tx, y0 + ty, y1 - ty
    w, h = x1 - x0, y1 - y0
    # the size's shape about the centre
    if w / h > aspect:
        nw = int(round(h * aspect))
        x0 += (w - nw) // 2
        w = nw
    else:
        nh = int(round(w / aspect))
        y0 += (h - nh) // 2
        h = nh
    pw = int(round(ph * aspect))
    return im.crop((x0, y0, x0 + w, y0 + h)).resize((pw, ph), Image.LANCZOS)


def strip(out, aspect, ph, arts):
    panels = [art_panel(a, aspect, ph) for a in arts]
    pw = panels[0].width
    W = len(panels) * pw + (len(panels) + 1) * GAP
    H = ph + 2 * GAP
    sheet = Image.new("RGB", (W, H), CREAM)
    rects = []
    for i, p in enumerate(panels):
        x = GAP + i * (pw + GAP)
        sheet.paste(p, (x, GAP))
        rects.append([x, GAP, pw, ph])
    sheet.save(out, optimize=True)
    return {"w": W, "h": H, "panels": rects}


def main(argv):
    cmd = argv[1]
    opt = {argv[i]: (argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else True) for i in range(2, len(argv)) if argv[i].startswith("--")}
    if cmd == "detect":
        print(json.dumps(detect(argv[2], int(opt.get("--panels", 3)), bool(opt.get("--window"))), indent=1))
    elif cmd == "shade":
        quads = json.load(open(argv[3]))
        print(json.dumps(shade(argv[2], quads, argv[4], opt.get("--ref", "self"))))
    elif cmd == "strip":
        arts = [a for i, a in enumerate(argv[3:], 3) if not a.startswith("--") and not argv[i - 1] in ("--aspect", "--h")]
        print(json.dumps(strip(argv[2], float(opt["--aspect"]), int(opt.get("--h", 560)), arts)))
    elif cmd == "clean":
        rgb, a = load(argv[2])
        print(json.dumps([cleanliness(rgb, quad_of(c)) for c in interiors(rgb, a, int(opt.get("--panels", 3)))]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
