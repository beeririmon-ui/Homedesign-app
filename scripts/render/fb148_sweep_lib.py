"""the latest published FB128 / FB130 manifest of every frame: {(style, room, frame): (path, manifest)}"""
import glob
import json
import os
import re


def frames(repo):
    out = {}
    for f in glob.glob(os.path.join(repo, 'assets/renders/**/manifest-wheels-fb1[23]*.json'), recursive=True):
        m = json.load(open(f))
        k = (m['style'], m['room'], m['frame'])
        r = re.search(r'-r(\d+)-', os.path.basename(f))
        r = int(r.group(1)) if r else 1
        if k not in out or r > out[k][0]:
            out[k] = (r, f, m)
    return {k: v[1:] for k, v in out.items()}
