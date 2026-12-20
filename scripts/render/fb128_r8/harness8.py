"""harness8.py: a gate copy of the MB0 frame dir for round 8 (the real gates.json, defaults.png and pix files stay as QA saw
them). Each step dir is new; layer/shadow/light/cut/rec are hard links to the frame's files (read only), or, with `B`, the
round-8 fixed files (<step>/r8/) for d-pillowcases-r and v-bedding-4. Then wheel_fb128.stack runs on the copy.

usage: HD_SCRATCH=... python3 harness8.py A|B
"""
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

tag = sys.argv[1]
src = os.path.join(W.SCR, 'fb128', 'MB0')
dst = os.path.join(W.SCR, 'fb128r8', tag, 'MB0')
R8 = {'d-pillowcases-r', 'v-bedding-4'} if tag == 'B' else set()
if os.path.isdir(dst):
    shutil.rmtree(dst)
os.makedirs(dst)
shutil.copy(os.path.join(src, 'cfg.json'), os.path.join(dst, 'cfg.json'))
c = W.load_cfg(os.path.join(src, 'cfg.json'))
for sid in list(c['steps']) + ['none']:
    s, d = os.path.join(src, sid), os.path.join(dst, sid)
    os.makedirs(d)
    for fn in ('layer.png', 'shadow.png', 'light.png', 'cut.json', 'rec.json'):
        p = os.path.join(s, 'r8', fn) if (sid in R8 and fn in ('layer.png', 'shadow.png')) else os.path.join(s, fn)
        if os.path.exists(p):
            os.link(p, os.path.join(d, fn))
c2 = W.load_cfg(os.path.join(dst, 'cfg.json'))
W.stack(c2)
