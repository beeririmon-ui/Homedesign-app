"""still12.py: FB128 round 12. Index the QA-passed still R-nordic-master-studio-still-trinket-dish-2-v3.webp
(status/qa/fb128-nordic-wheels-qa.json round11, R10-1 closed), HD_PUBLIC=0 only (rule 7):
  - a new item in assets/renders/fb122-post-fade-2026-12-19/index.json (the still index of the original), the original and
    -v2 items/files untouched;
  - a new row in assets/manifest.json;
  - the d-trinket-r wheel set (trinket-dish-cj-organic-ceramic-tray-black) studio in manifest-wheels-fb128-MB0.json and -MB1.json
    (wheels and its mirror) -> -v3, in a new block wheels_fb128_r12; the manifests' asset rows re-hashed.
No product strip reference exists in the render manifests (checked); data/ is not touched (the card's in_room SKU flip is the
manager's). usage: python3 still12.py [--dry]
"""
import hashlib
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATE = '2026-12-20'
DIR = 'assets/renders/fb122-post-fade-2026-12-19'
ORIG, V3 = 'R-nordic-master-studio-still-trinket-dish-2', 'R-nordic-master-studio-still-trinket-dish-2-v3'
SHA = {ORIG: '4a8e5103b87dd23f6dc49c0877cfff482086cc257fce1e8d814d768236fa8e48',
       ORIG + '-v2': 'd6ab530210682e1f4dadeab0230f9c61008a8c75c1646069e43522990cd28062',
       V3: '504960688d7eee1c6e98f42e7a613ad792421915b7c582f50277d69feeb17a36'}
STATUS = "QA-passed (status/qa/fb128-nordic-wheels-qa.json round11, R10-1 closed); HD_PUBLIC=0 only (rule 7)"
SET = 'trinket-dish-cj-organic-ceramic-tray-black'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main():
    dry = '--dry' in sys.argv
    qa = json.load(open(os.path.join(REPO, 'status/qa/fb128-nordic-wheels-qa.json')))['round11']
    q = qa['still'][V3 + '.webp']
    if not q['verdict'].startswith('PASS') or q['sha256'] != SHA[V3]:
        raise SystemExit('QA round 11 does not pass this file')
    for k, h in SHA.items():
        if sha(os.path.join(REPO, DIR, k + '.webp')) != h:
            raise SystemExit(f'{k}.webp sha256 != {h[:8]}')
    v3p = f'{DIR}/{V3}.webp'
    ixp = os.path.join(REPO, DIR, 'index.json')
    ix = json.load(open(ixp))
    if V3 in ix['items']:
        raise SystemExit('already indexed')
    o = ix['items'][ORIG]
    ix['items'][V3] = dict(
        set=o['set'], card_id=o['card_id'], sku='CJYD314160101AZ (Sand #D6C3A3, ruling 6)', derived_from=f'{DIR}/{ORIG}.webp',
        derived_from_sha256=SHA[ORIG], tool='scripts/render/fb128_r11/still11.py',
        how='$0 code recolour of the dish only (watershed silhouette; 0 px outside it changed), status/fb128-nordic-wheels.json round11.still_fix_B',
        decision='fixed', use='v3', webp=f'{V3}.webp', sha256=SHA[V3], bytes=os.path.getsize(os.path.join(REPO, v3p)),
        size=[512, 512], colour=q['colour'], qa=dict(verdict=q['verdict'], ref='status/qa/fb128-nordic-wheels-qa.json round11'),
        ok=True, added=DATE, note='indexed after the run: counts describe the MOCK39 run and are not changed; the original and -v2 are kept as backups')
    AMp = os.path.join(REPO, 'assets/manifest.json')
    AM = json.load(open(AMp))
    aid = 'fb122-post-fade-nordic-master-studio-still-trinket-dish-2-v3-webp'
    if any(a.get('id') == aid or a.get('path') == v3p for a in AM['assets']):
        raise SystemExit('asset row exists')
    mans = {}
    for fr in ('MB0', 'MB1'):
        mp = os.path.join(REPO, f'assets/renders/master/nordic/fb128-2026-12-19/manifest-wheels-fb128-{fr}.json')
        m = json.load(open(mp))
        w = m['wheels']['trinket-dish']
        assert m['trinket-dish']['wheel'] == w
        s = w['sets'][SET]
        if s['step'] != 'd-trinket-r' or s['studio'] != f'{DIR}/{ORIG}.webp':
            raise SystemExit(f'{fr}: unexpected d-trinket-r set')
        s['studio_previous'] = s['studio']
        s['studio'] = v3p
        s['studio_note'] = ('thumbnail: -v3 (QA round 11 PASS, R10-1 closed; Sand #D6C3A3, core dE00 1.16). The original and -v2 '
                            'stay in the repo as backups. The card data/ still marks the black SKU in_room: the card owner flips it '
                            'before HD_PUBLIC=1')
        m['trinket-dish'] = dict(wheel=w)
        m['wheels_fb128_r12'] = dict(date=DATE, brief='status/fb128-nordic-wheels.json round12',
                                     qa='status/qa/fb128-nordic-wheels-qa.json round11 (thumbnail)', status=STATUS,
                                     tool='scripts/render/fb128_r12/still12.py',
                                     changed={f'wheels.trinket-dish.sets.{SET}.studio': f'{DIR}/{ORIG}.webp -> {v3p}'},
                                     layers='unchanged (no row, layer, shadow or light file touched)',
                                     strip='no product strip reference in this manifest')
        mans[fr] = (mp, m)
    if dry:
        print(json.dumps(ix['items'][V3], indent=1)[:800]); print(list(mans))
        return
    json.dump(ix, open(ixp, 'w'), indent=1, ensure_ascii=False)
    for fr, (mp, m) in mans.items():
        json.dump(m, open(mp, 'w'), indent=1, ensure_ascii=False)
    AM['assets'].append(dict(id=aid, path=v3p, kind='studio still (FB20/FB29) 512 webp, the dish recoloured to the Sand SKU in code (R10-1 fix)',
                             room='master', style='nordic', slot='trinket-dish', card='trinket-dish-cj-organic-ceramic-tray-black',
                             recipe=f'{DIR}/index.json', created='2026-12-20', model='code', tokens=0, status=STATUS,
                             sha256=SHA[V3], bytes=os.path.getsize(os.path.join(REPO, v3p)),
                             note='thumbnail of the d-trinket-r wheel set in MB0 and MB1; the original and -v2 kept as backups'))
    for a in AM['assets']:
        for fr, (mp, m) in mans.items():
            if a.get('id') == f'fb128-nordic-master-{fr}-manifest-wheels':
                a.update(sha256=sha(mp), bytes=os.path.getsize(mp), updated=DATE,
                         note='round 12: d-trinket-r studio -> trinket-dish-2-v3 (still12.py)')
    json.dump(AM, open(AMp, 'w'), indent=1, ensure_ascii=False)
    print('indexed', v3p, 'and switched MB0/MB1 d-trinket-r studio')


if __name__ == '__main__':
    main()
