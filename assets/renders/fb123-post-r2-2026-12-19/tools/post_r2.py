"""MOCK41: the same studio post and gate as MOCK40 (fb123-post-2026-12-19/tools/post.py: studio.from_raw with the MOCK39 border
fade, then check2.py spec 2.1 with raw_edge <= 1.0), on the QA passes of
  retake       qa/qa-fb123-retakes-2026-12-19.json (verdict "pass"; each supersedes its original QA id)
  post-retake  qa/qa-fb123-post-retakes-2026-12-19.json (verdict "pass"); vanity-sconces-3 with QA's colourfix toward the card
               hex #D8C3A5 (exposure-matched dE00 <= 3.5 after the fade, as MOCK40's basket)
read-only from the session scratch the raws were made in (FB123_RAWS/<src_path>). A recipe per id (tools/recipes.json) when the
default code mask tore at the eye.
  HD_SCRATCH=<scratch> FB123_RAWS=<dir> python3.12 -I -B post_r2.py <result.json> [workers] [only,stems]"""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
REPO = '/home/user/homedesign-app'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, f'{REPO}/assets/renders/fb123-post-2026-12-19/tools')
import post  # noqa: E402  (MOCK40's one() and gate())
RAWS = os.environ['FB123_RAWS']
QAS = {'retake': f'{REPO}/qa/qa-fb123-retakes-2026-12-19.json', 'post-retake': f'{REPO}/qa/qa-fb123-post-retakes-2026-12-19.json'}
FIX = {'R-warm-modern-bath-studio-still-vanity-sconces-3': '#D8C3A5'}   # QA: colourfix toward the card hex, then check2 <= 3.5
_RF = os.environ.get('POST_R2_RECIPES') or os.path.join(HERE, 'recipes.json')   # a trial set of recipes (scratch)
RECIPE = json.load(open(_RF)) if os.path.exists(_RF) else {}


def one(job):
    qid = job[0]
    if 'mirror' in job[2]:   # skill 6: a directionless product lit from the wrong side, mirrored in code (pixcheck: QA's, on the raw)
        from PIL import Image
        m = f"{post.ST}/raw-mirror/{qid}.png"; os.makedirs(os.path.dirname(m), exist_ok=True)
        Image.open(job[1]).transpose(Image.FLIP_LEFT_RIGHT).save(m)
        rcp = '+'.join(x for x in job[2].split('+') if x != 'mirror')
        r = one((qid, m, rcp) + tuple(job[3:]))
        r[1].update(src=job[1], mirror=True, recipe=job[2]); return r
    if qid in FIX:   # MOCK40's colourfix2 path (its basket), toward this id's hex
        post.BASKET, post.BASKET_HEX = qid, FIX[qid]
    return post.one(job)


def jobs():
    j = {}
    for st, f in QAS.items():
        for k, v in json.load(open(f)).items():
            if isinstance(v, dict) and str(v.get('verdict', '')).strip() == 'pass':
                j[k] = (st, os.path.join(RAWS, v['src_path']), RECIPE.get(k, ''))
    return j


if __name__ == '__main__':
    os.makedirs(f'{post.ST}/out', exist_ok=True)
    J = jobs()
    only = sys.argv[3].split(',') if len(sys.argv) > 3 else None
    prev = json.load(open(sys.argv[1]))['results'] if only and os.path.exists(sys.argv[1]) else {}
    todo = [(k, s, r) for k, (_, s, r) in sorted(J.items()) if not only or k in only]
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 4) as ex:
        res = dict(prev, **dict(ex.map(one, todo)))
        circle = lambda w: w and all(p.startswith(('product r', 'shadow r')) for p in w.split('; '))
        again = [(k, s, r, 0.68) for k, s, r in todo if not res[k]['ok'] and circle(res[k]['why'])]
        for k, v in ex.map(one, again):
            v['first'] = dict(fill=0.72, why=res[k]['why']); res[k] = v
    json.dump(dict(jobs={k: list(v) for k, v in J.items()}, results=res), open(sys.argv[1], 'w'), indent=1)
    print(len(J), 'ids;', len(again), 'framed at 0.68;', sum(v['ok'] for v in res.values()), 'clear check2')
    for k, v in sorted(res.items()): print(' ', 'ok ' if v['ok'] else 'BAD', k, v.get('why', ''), v.get('colour_fix', {}).get('de00_after', ''))
