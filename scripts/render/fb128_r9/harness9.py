"""harness9.py: a gate copy of a frame dir for round 9 (the real gates.json, defaults.png and pix files stay as QA saw
them): hard links to the frame's files, with every round-9 fix (<step>/r9/ layer, shadow, light) in place of the step's
files; then wheel_fb128.stack on the copy (per-step RND2, the pasted test, pixcheck, every overlap-group combination).
usage: HD_SCRATCH=... python3.12 harness9.py MB0|MB1      (log: the stdout; gates: $HD_SCRATCH/fb128r9/<frame>/gates.json)"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

R9 = {'MB0': {'d-vase', 'd-candles', 'd-right', 'd-magazine', 'd-pillowcases-r'}, 'MB1': {'d-right'}}
fr = sys.argv[1]
src = os.path.join(W.SCR, 'fb128', fr)
dst = os.path.join(W.SCR, 'fb128r9', fr)
if os.path.isdir(dst):
    shutil.rmtree(dst)
os.makedirs(dst)
shutil.copy(os.path.join(src, 'cfg.json'), os.path.join(dst, 'cfg.json'))
c = W.load_cfg(os.path.join(src, 'cfg.json'))
for sid in list(c['steps']) + ['none', '__none__']:
    s, d = os.path.join(src, sid), os.path.join(dst, sid)
    os.makedirs(d, exist_ok=True)
    for fn in ('layer.png', 'shadow.png', 'light.png', 'cut.json', 'rec.json'):
        p = os.path.join(s, 'r9', fn) if (sid in R9[fr] and fn in ('layer.png', 'shadow.png', 'light.png')) else os.path.join(s, fn)
        if os.path.exists(p):
            os.link(p, os.path.join(d, fn))
print('r9 steps in the copy:', sorted(R9[fr]))
W.stack(W.load_cfg(os.path.join(dst, 'cfg.json')))
