"""MOCK24 (2026-12-10): the plain stack compose of the render folders that compose their default frame in one pass and round
once (M0-MED's tools/split_m0med.py `compose`, M0-MC's tools/split_m0mc.py `compose`, the Nordic tour frame's): per row in
z order the shadow multiplies, then the layer (straight alpha); then every light screens, times (1 - every alpha). Read by
tools/tour/gate_stack.py for a config whose gate names `site/tools/tour/compose_stack.py` (a folder whose own module has
another signature: M0-MC's takes (rgba, grey shadow) rows; or none in the repo: M0-N's tour frame). Read only.

`compose64` is M0-MC's arithmetic (float64), `compose` M0-MED's and M0-N's (float32): the one rounding at the end makes the
precision part of the frame.
"""
import numpy as np


def _compose(base, layers, lights, skip, dt):
    acc = base.astype(dt) / 255
    aa = np.zeros(acc.shape[:2], dt)
    for k, L8, S8 in layers:
        if k in skip:
            continue
        acc = acc * (S8.astype(dt) / 255)
        a = L8[..., 3:4].astype(dt) / 255
        acc = acc * (1 - a) + L8[..., :3].astype(dt) / 255 * a
        aa = 1 - (1 - aa) * (1 - a[..., 0])
    for _k, G8 in lights:
        g = G8.astype(dt) / 255 * (1 - aa)[..., None]
        acc = 1 - (1 - acc) * (1 - g)
    return np.clip(np.rint(acc * 255), 0, 255).astype(np.uint8)


def compose(base, layers, lights, skip=()):
    return _compose(base, layers, lights, skip, np.float32)


def compose64(base, layers, lights, skip=()):
    """M0-MC (tools/split_m0mc.py): the same order in float64, in channel values: o * s / 255, then over, then
    255 - (255 - o) * (1 - L / 255 * keep)"""
    o = base.astype(np.float64)
    keep = np.ones(o.shape[:2])
    for k, L8, S8 in layers:
        if k in skip:
            continue
        a = L8[..., 3:4].astype(np.float64) / 255
        o = o * (S8[..., :1].astype(np.float64) / 255)
        o = L8[..., :3] * a + o * (1 - a)
        keep *= 1 - a[..., 0]
    for _k, G8 in lights:
        o = 255 - (255 - o) * (1 - G8.astype(np.float64) / 255 * keep[..., None])
    return np.clip(np.round(o), 0, 255).astype(np.uint8)
