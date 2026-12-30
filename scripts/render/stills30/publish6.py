import sys,os,json,hashlib,datetime; S=os.environ.get('W_STILLS30','/tmp/claude-0/s/413234451779/scratchpad/stills').rstrip('/')+'/'; sys.path.insert(0,S)
import numpy as np,cv2,recipes,gate2
from lmap import M
REPO='/home/user/homedesign-app/'; D='assets/renders/stills-2026-12-30/'; A=REPO+D; now=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
src=open(S+'gate.py').read(); exec(src[src.index('lab=lambda'):src.index('def em(')])
def wr(p,o): json.dump(o,open(p+'.tmp6','w'),indent=1,ensure_ascii=False); os.replace(p+'.tmp6',p)
IDS=open(S+'ids6').read().split(); G=json.load(open(S+'gate.json')); G2=gate2.run(quiet=True)
qa={}
for f in 'ab':
    d=json.load(open(REPO+f'docs/qa/stills30-{f}-2026-12-30.json'))
    for x in max([v for v in d.values() if isinstance(v,list)],key=len): qa[x['still'].replace('still-s30-','')]=x['verdict']
# main colour read from the SKU photo (hex); 'over' = an overexposed or dark photo, the number is a bound
K=dict(zip('duvet-milktea duvet-silvergray duvet-lightgray duvet-khaki duvet-yellow duvet-beangreen duvet-darkgreen runner-darkgrey runner-sage runner-olive runner-linen runner-lightgrey runner-white runner-moss towel2-linen towel2-moss towel1-moss towel2-terra towel1-terra lumbar-red pillow-red lumbar-apricot lumbar-pink rope-darkgrey rope-lightgrey halfshade-lightgray waffle-beige waffle-pink curtain-short-coffee brown-waffle-shower green-waffle-shower x-waffle-butter x-bean-chenille x-grey-mat round-pump-greige flat-pad flat-pad-lightgrey x-pad-ricegray x-pad-ricewhite chenille-flange patchwork-cord wide-cord-green hemp-throw openwork-turmeric pine-pegs walnut-bin x-gauze-yellow x-gauze-gray boucle-cream chunky-rope rattan-cup rimmed-plate chenille-slipcover light-wood-bowl two-ear ring-vase relief-jug ovoid-whitewash triangle-runner walnut-tray-25 x-halfshade-beige jute-box x-hemp-tiers chip-baskets spiral-disc-red'.split(),
 'C0B192 B4B4B3 A5A29C A69D93 D0B06A ABB190 727D6D 6E6C73 827653 3F3210 C9C0AA B5B0AD CBD2DC 757B57 C1B8B1 606034 606034 9D4932 9D4932 863531 863531 F1D3BD DABDBE 46474B 7F7E83 BFBFB7 BBB19F C8A49E A7896F 34231C 717A65 DCD4BF 909A8A 95979B B6A88D D0C6AA C9C5B4 F2EDE3 FCF5ED 727051 808368 9EA59E BFCCBA B5933B B48F57 6A4B35 E3DABC B6B5B3 DCD2C7 C5BCB2 CD9C75 E4DAD1 C2B3A6 B48052 E8E6D9 BCADA4 E1DCC8 C3B9AD B29F86 7A4730 BCBBAF CABCA8 C5B198 D19A5B 9C7868'.split()))
OVER={'x-pad-ricegray','x-pad-ricewhite','lumbar-apricot','ring-vase','ovoid-whitewash','runner-olive','chunky-rope'}
NEW={'planter-red-2':'the added foot is cut away and a flat wide bottom drawn, from our own still','ring-chamberstick':'our own 3D body in code (disc 11 cm, tube, ring touching it, brown specks); the text shot is not used','x-pleat-walnut':'our own still: the arm is half as long, the shade lower (about 1.7 wide to 1 high), the backdrop new','x-pumpkin':'our own 3D body in code (height 0.42 of the width, round sides, 18 ribs); the text shot is not used'}
WHY={'x-tulip':'two lamps, 1.25 wider','x-clay-pillars':'one piece, as it is sold','x-wood-pegs':'one shadow to the right; the 8 cm peg still reads short because of the angle of the shot','x-branch-ball':'the straight part of the arm is 14% of the picture shorter; plug and cord below the arm are not in the picture','goose-opal-pair':'the globe 1.26 taller, height/width now about 0.87','x-travertine-d':'the body 1.18 wider, the ragged left side drawn again','x-ovals-pair':'the lantern completed from its own right half and set twice','halfshade-lightgray':'the white band is now the cloth and its weave','rope-lightgrey':'neutral grey, lightness 58 (photo 53 on the shaded side, 69 on the lit side)','paddles':'less red, golden brown','duvet-silvergray':'b +2','duvet-milktea':'a +2'}
OUT={'curtain-diamond':'the wide lace band with diamonds cannot be made from any picture we have','x-tassel-curtain':'the small cream tassels cannot be made from any picture we have','hyacinth-round-bin':'the long broad leaves and the taper need a new shot','patina-set':'the shape and the rough patina need a new shot','green-cruet-set':'the conical shoulder and the lumpy glaze need a new shot','plaid-green':'tried once: the check drawn in code on our own cushion looks printed on','ring-board':'tried once: the board drawn in code looks artificial beside the others'}
MP=A+'manifest.json'; F=json.load(open(MP)); C=[]; ch={}
for r in F['stills']:
    i=r['still'][10:]; g2=G2.get(i); im=cv2.imread(S+f'out/{i}.png'); m=cv2.erode((cv2.imread(S+f'out/{i}-mask.png',0)>127).astype(np.uint8),np.ones((7,7),np.uint8))>0; c=main(lab(im)[m]) if i not in OUT else None
    if i in OUT: r.update(status='left out: needs a new shot, no credit',left_out=OUT[i],on_site_allowed=False); continue
    if i in IDS:
        f=D+f'stills/still-s30-{i}--v2.webp'; 
        if 'previous' not in r: r['previous']=dict(layer=r['layer'],sha256=r['sha256'],post=r['post'],qa=qa.get(i),note=r.get('note'))
        cv2.imwrite(REPO+f,im,[cv2.IMWRITE_WEBP_QUALITY,90]); q=json.load(open(S+f'out/{i}.json')); g=G[i]
        r.update(layer=f,sha256=hashlib.sha256(open(REPO+f,'rb').read()).hexdigest(),batch=6,version=2,post=dict(tool='scripts/render/stills30/cutfix.py',recipe=f"cutops.py F['{i}']"),note=NEW.get(i) or WHY.get(i) or ('fixed as QA asked' if qa.get(i)=='fail' else 'lightness set to the SKU photo'),status='waits on QA (FOR-QA-STILLS-30-6); HD_PUBLIC=0')
        if i in('ring-chamberstick','x-pumpkin'): r['source']='our own 3D body in code'; r['prompt_records']=[]
        r['check'].update(supplier_pixels=dict(verdict=g['pix'],photos=g['photos'],inliers=g['inl'],ncc=g['ncc']),backdrop_lab=q['bg'],height_over_width_seen=q['hw'],fill=q['fill'],centre=q['centre'],shadow_right_left=q['shadow_R_L']); r['check'].pop('colour',None); ch[r['still']]=f
        t=np.full((278,256,3),255,np.uint8); t[:256]=cv2.resize(im,(256,256),interpolation=cv2.INTER_AREA); cv2.putText(t,i[:34],(3,271),0,.4,(40,40,40),1,16); C.append(t)
    r['check']['lab']=[round(float(v),1) for v in c]
    if i in K: t=hl(K[i]); r['check']['against_sku_photo']=dict(sku_lab=[round(float(v),1) for v in t],dL=round(float(c[0]-t[0]),1),da=round(float(c[1]-t[1]),1),db=round(float(c[2]-t[2]),1),**(dict(note='the photo is overexposed, shaded or tinted: the lightness is only a bound') if i in OVER else {}))
    r['check']['proportion']=dict(seen=g2['seen'],card_range=g2['card_range']); r['check']['backdrop_patch_px']=g2['backdrop']['light']
F['updated']=now; F['note_v2']='2026-12-30, FOR-QA-STILLS-30-6: %d stills made again in code at $0 under new names (--v2); the earlier file is kept in "previous". %d stills are left out (left_out).'%(len(C),len(OUT)); wr(MP,F)
while len(C)%8: C.append(np.full_like(C[0],255))
cv2.imwrite(A+'sheets/stills-30-6.jpg',np.vstack([np.hstack(C[a:a+8]) for a in range(0,len(C),8)]),[1,90])
P=REPO+'status/stills-missing-2026-12-30.json'; T=json.load(open(P)); by={r['layer'] if 'previous' not in r else r['previous']['layer']:r for r in F['stills']}
for x in T['items']:
    r=by.get(x.get('still')); 
    if not r: continue
    if 'left_out' in r: x.update(plan='needs a new shot',why=r['left_out'])
    elif 'previous' in r: x.update(still=r['layer'],batch=6)
wr(P,T)
V=REPO+'status/render-fb148-verdicts.json'; v=json.load(open(V))
rows=[r for r in F['stills'] if r.get('version')==2]
v['FOR-QA-STILLS-30-6']=dict(note='Second pass of the studio stills, $0, code only: the 30 code fails of batches 1-5, 4 of the 11 new-shot fails (from our own still or our own 3D body), and 11 colour corrections (lightness against the SKU photo, and the two duvets). Rows: manifest.json, "version": 2; the earlier file is in "previous". Two gates are new (scripts/render/stills30/gate2.py): height/width against the card, light patches on the backdrop. Left out: 7, see left_out.',sheet=D+'sheets/stills-30-6.jpg',manifest=D+'manifest.json',counts=dict(code_fails=sum(qa.get(r['still'][10:])=='fail' and r['still'][10:] not in NEW for r in rows),rescued_new_shot=len(NEW),colour=sum(qa.get(r['still'][10:])!='fail' for r in rows)),stills=[r['still']+'--v2' for r in rows],left_out=OUT)
wr(V,v); print(v['FOR-QA-STILLS-30-6']['counts'],len(rows),[r['still'] for r in F['stills'] if abs(r['check'].get('against_sku_photo',{}).get('dL',0))>8 and 'left_out' not in r],[ (r['still'],r['check']['against_sku_photo']['dL']) for r in rows if 'against_sku_photo' in r['check']])
