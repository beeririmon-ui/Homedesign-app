import sys,os,json,glob,shutil,hashlib,datetime; S=__import__('os').environ.get('W_STILLS30','/tmp/claude-0/s/413234451779/scratchpad/stills/'); sys.path.insert(0,S)
import numpy as np,cv2
from lmap import M; import recipes; R=recipes.R
REPO=__import__('os').path.abspath(__import__('os').path.join(__import__('os').path.dirname(__file__),'../../..'))+'/'; D='assets/renders/stills-2026-12-30/'; A=REPO+D
L=json.load(open(S+'looks.json')); G=json.load(open(S+'gate.json')); SP={}
for f in ('specs1','specs2','specs3','specs4'): SP.update(json.load(open(S+f+'.json')))
NOTE={'seagrass-38':'a little more golden than the SKU straw','ring-board':'mirrored for the light: the hole is at the top right here, top left in the SKU photo (the board has two faces)','x-tulip':'the arch is taller and the shade slimmer than the SKU (accepted before for the rooms); a new shot needs credit','gauze-khaki':'two shots drew ribs, not the square grid; this is our own grid-gauze still of the sibling blanket in the khaki of the SKU: compare the weave','x-leaf-black':'QA passed it before with a note: less wavy than the SKU','hyacinth-round-bin':'the braids are smaller than the big leaves of the SKU','toy-bunny':'the collar is a stronger yellow than the ochre of the SKU','sage-runner':'a little mintier than the SKU, less melange','x-grey-mat':'the relief is denser than the SKU; colour lightened in code','faceted-cup':'drawn in code (3D body, exact facets), the wood taken from our own walnut board shot: two text shots drew a waist','curtain-diamond':'the lace diamonds are smaller than the SKU','charcoal-shower':'three ring holes seen on the fold','paddles':'widened 1.18 in code to 25 cm; the body colour is redder than the SKU','crank-mills':'the steel cap is a little higher than the SKU','ring-chamberstick':'almost no speckles; the base is a little thicker','x-wood-pegs':'the medium peg (8 cm) reads shorter because of the angle','x-beam-ball':'one lamp shown; the slot name says a pair','walnut-bin':'less taper than the SKU','pedestal-trays':'the white reads a little cool','x-branch-ball':'plug and switch are outside the picture','two-ear':'dents a little stronger than the SKU','flat-pad':'one still for the 110 and the 130 cm pad','x-rope-lantern':'cord and floor shadow cleaned in code'}
def plan(i):
    t,k=R[i]
    if t=='pair': return plan(k['src'])
    if t=='ex': return 'recolour' if k.get('hex') else 'exists'
    return 'recolour' if k.get('src') and k['src'] not in('faceted-cup-3d',) and i not in('duvet-milktea','waffle-white','lumbar-ivory','pillow-red','towel2-linen','towel1-terra','runner-linen','rope-lightgrey') else ('recolour' if i=='gauze-khaki' else 'new')
by={}
for k,i in M.items(): by.setdefault(i,[]).append(k)
def pr(i):
    s=[x for k in by[i] for x in L[k]['seen']]; return (not any(':1/' in x for x in s), all(x=='shop' for x in s), -len(s), i)
ids=sorted(by,key=pr); n=len(ids); B=[ids[a:a+41] for a in range(0,n,41)]; print(n,[len(b) for b in B])
os.makedirs(A+'stills',exist_ok=True); os.makedirs(A+'sheets',exist_ok=True); os.makedirs(A+'raw',exist_ok=True)
rows=[]; now=datetime.datetime.utcnow().isoformat(timespec='seconds')+'+00:00'
for b,bt in enumerate(B,1):
    C=[]
    for i in bt:
        im=cv2.imread(S+f'out/{i}.png'); f=f'stills/still-s30-{i}.webp'; cv2.imwrite(A+f,im,[cv2.IMWRITE_WEBP_QUALITY,90])
        t,k=R[i]; base=k.get('src',i) if t!='ex' else None
        if t=='pair': b0=k['src']; t0,k0=R[b0]; base=k0.get('src',b0) if t0!='ex' else None; ex_=k0.get('file')
        else: ex_=k.get('file')
        pj=sorted(glob.glob(REPO+f'assets/prompts/stills-2026-12-30/STILLS30-{base}*.json')) if base else []; pj=[os.path.relpath(p,REPO) for p in pj if p.endswith((f'-{base}.json',f'-{base}-t2.json'))]
        if i=='gauze-khaki': ex_='bedspread-cj-muslin-grid-gauze-sage-160x220--white'
        g=G[i]; kp={a:v for a,v in k.items() if a not in('file',)}
        rows.append(dict(still=f'still-s30-{i}',layer=D+f,sha256=hashlib.sha256(open(A+f,'rb').read()).hexdigest(),batch=b,plan=plan(i),
          products=[dict(card_id=L[q]['card'],sku=L[q]['sku'],option=L[q]['values'],product_ids=sorted(set(L[q]['variants'])),slot=L[q]['slot'],dims_cm=L[q]['dims'],used=L[q]['seen']) for q in by[i]],
          source=('our own earlier still '+ex_) if ex_ else ('our own 3D body in code, wood from our own still' if i=='faceted-cup' else 'text-only still'),prompt_records=pj,post=dict(tool=t,**{a:v for a,v in kp.items()}),facts=(SP.get(base) or {}).get('facts'),
          check=dict(supplier_pixels=dict(verdict=g['pix'],photos=g['photos'],inliers=g['inl'],ncc=g['ncc']),colour=dict(de00_exposure_matched=g['de00_exposure_matched'],against=g['colour_ref'],note='a card hex can be of another colour of the card' if g['colour_ref']=='card hex' else None),backdrop_lab=g['bg'],height_over_width_seen=g['hw'],fill=g['fill'],centre=g['centre'],shadow_right_left=g['shadow_R_L'],eye='compared beside the SKU photo'),note=NOTE.get(i),status="waits on QA; HD_PUBLIC=0"))
        c=np.full((278,256,3),255,np.uint8); c[:256]=cv2.resize(im,(256,256),interpolation=cv2.INTER_AREA); cv2.putText(c,i[:34],(3,271),0,.4,(40,40,40),1,16); C.append(c)
    while len(C)%7: C.append(np.full_like(C[0],255))
    cv2.imwrite(A+f'sheets/stills-30-{b}.jpg',np.vstack([np.hstack(C[a:a+7]) for a in range(0,len(C),7)]),[1,90])
for p in glob.glob(S+'raw/*.png'):
    n0=os.path.basename(p)[:-4]
    if n0.startswith('_') : continue
    cv2.imwrite(A+f'raw/{n0}.webp',cv2.imread(p),[cv2.IMWRITE_WEBP_QUALITY,86])
json.dump(dict(id='stills-2026-12-30',created=now,by='render-agent',approval='FB153',note='Studio stills for products that show only their name in the wheel or on the product page. Same register as the FB148 stills: one row a still with card, SKU and option. No supplier picture went into a call or a file. raw/ = the paid returns. post = the parameters of scripts/render/stills30/recipes.py.',site_use='for each row and product: {scope: "still", still, card_id, layer, verdict, on_site_allowed} in the QA file, and the option values in FB148_SKU of site/tools/make-stills.ts (the option is written here); a still that serves several cards or SKUs needs one row each',model='gemini-3.1-flash-image 1K, text only',spend_usd=9.315,images=138,stills=rows),open(A+'manifest.json','w'),indent=1,ensure_ascii=False)
# the list
prints=[dict(product=r['variant'],card_id=r['card'],name=r['name'],used=r['seen'],plan='blocked',why='print or framed art: waits for PR1') for r in json.load(open(S+'missing1.json')) if r['card'] and r['card'].startswith('framed') and 'straw' not in r['card']]
st=[k for k in L if 'straw-woven-wall-plates' in k]
prints+=[dict(product=v,card_id=L[k]['card'],sku=L[k]['sku'],used=L[k]['seen'],plan='blocked',why='real straw plates, not a print: the only still we have shows the material, not the four patterns of the SKU; a new shot needs credit') for k in st for v in sorted(set(L[k]['variants']))]
ph=[dict(product=r['variant'],used=r['seen'],plan='out',why='a stand-in with no product to sell') for r in json.load(open(S+'missing1.json')) if not r['card']]
it=[]
for q in rows:
    for p in q['products']:
        for v in p['product_ids']: it.append(dict(product=v,card_id=p['card_id'],sku=p['sku'],colour=p['option'],used=p['used'],default_in=[x.split(':')[0] for x in p['used'] if ':1/' in x],plan=q['plan'],still=q['layer'],batch=q['batch']))
it.sort(key=lambda x:(not x['default_in'],-len(x['used'])))
import collections; cn=collections.Counter(x['plan'] for x in it+prints)
json.dump(dict(date='2026-12-30',by='render-agent',basis='the tour files of the MOCK66 working copy as built at 08:45 UTC, plus the shop products with no studio picture; prints and framed art left out (PR1)',counts=dict(products=dict(cn),stills=dict(collections.Counter(r['plan'] for r in rows))),items=it,blocked=prints,out=ph),open(REPO+'status/stills-missing-2026-12-30.json','w'),indent=1,ensure_ascii=False)
print(cn,collections.Counter(r['plan'] for r in rows),len(prints),len(ph)); json.dump(B,open(S+'batches.json','w'))
