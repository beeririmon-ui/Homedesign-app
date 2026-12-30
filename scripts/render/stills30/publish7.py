import sys,os,json,hashlib,datetime; S=os.environ.get('W_STILLS30','/tmp/claude-0/s/413234451779/scratchpad/stills').rstrip('/')+'/'; sys.path.insert(0,S)
import numpy as np,cv2,gate2,gate85
REPO='/home/user/homedesign-app/'; D='assets/renders/stills-2026-12-30/'; A=REPO+D; now=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
src=open(S+'gate.py').read(); exec(src[src.index('lab=lambda'):src.index('def em(')])
def wr(p,o): json.dump(o,open(p+'.tmp7','w'),indent=1,ensure_ascii=False); os.replace(p+'.tmp7',p)
NOTE={'goose-opal-pair':'the globe drawn again as one smooth even curve, round at the bottom, height/width 0.87','x-branch-ball':'the whole shade, the arm shortened without a joint, cord added below the arm down to the edge of the picture. Two tiny marks stay on the arm (outer edge, and beside the cord). Page text: 3 m cord with switch and plug','toy-bunny':'the red strip in the right ear is now a shade of the cloth','round-pump-greige':'even greige: lit side L 73, shaded side 59, a 0.7, b 16; new shadow','x-pumpkin':'20 ribs, ten dark lines of one width in front, both sides alike, height 0.41 of the width; the outermost line on each side starts at half height','ring-chamberstick':'glazed: window light on the rims, warm joints, L 91 (lit side 93), b 5, small round specks','rope-lightgrey':'lit side L 66, rim up to 75, a 1, b -1 (QA asked for -2: on the cream field -2 looked blue)'}
OUT={'x-wood-pegs':'two tries in code: length and spacing are right, but a pale notch stays at the tip of every peg','x-pad-ricewhite':'two tries in code: the colour is right (top L 96, front 82), but the drawn shadow stops halfway and the right side seems to float'}
G=json.load(open(S+'gate.json')); G2=gate2.run(list(NOTE),quiet=True); MP=A+'manifest.json'; F=json.load(open(MP)); C=[]; flag=[]
for r in F['stills']:
    i=r['still'][10:]
    if i in OUT: r.update(status='left out: failed QA, two tries in code not right',left_out=OUT[i],on_site_allowed=False); continue
    if 'left_out' in r: continue
    if i in NOTE:
        assert r.get('version')!=3; f=D+f'stills/still-s30-{i}--v3.webp'; im=cv2.imread(S+f'out/{i}.png'); q=json.load(open(S+f'out/{i}.json')); g=G[i]
        r['previous']=dict(layer=r['layer'],sha256=r['sha256'],post=r['post'],qa='fail',note=r.get('note'),previous=r.get('previous')); cv2.imwrite(REPO+f,im,[cv2.IMWRITE_WEBP_QUALITY,90])
        m=cv2.erode((cv2.imread(S+f'out/{i}-mask.png',0)>127).astype(np.uint8),np.ones((7,7),np.uint8))>0; c=main(lab(im)[m])
        r.update(layer=f,sha256=hashlib.sha256(open(REPO+f,'rb').read()).hexdigest(),batch=7,version=3,post=dict(tool='scripts/render/stills30/cutfix.py',recipe=f"cutops3.py F['{i}']"),note=NOTE[i],status='waits on QA (FOR-QA-STILLS-30-7); HD_PUBLIC=0')
        r['check'].update(supplier_pixels=dict(verdict=g['pix'],photos=g['photos'],inliers=g['inl'],ncc=g['ncc']),backdrop_lab=q['bg'],height_over_width_seen=q['hw'],fill=q['fill'],centre=q['centre'],shadow_right_left=q['shadow_R_L'],lab=[round(float(v),1) for v in c],proportion=dict(seen=G2[i]['seen'],card_range=G2[i]['card_range']),backdrop_patch_px=G2[i]['backdrop']['light'])
        a=r['check'].get('against_sku_photo')
        if a: s=a['sku_lab']; a.update(dL=round(float(c[0]-s[0]),1),da=round(float(c[1]-s[1]),1),db=round(float(c[2]-s[2]),1))
        t=np.full((338,320,3),255,np.uint8); t[:320]=cv2.resize(im,(320,320),interpolation=cv2.INTER_AREA); cv2.putText(t,i,(3,333),0,.42,(40,40,40),1,16); C.append(t)
    r['check']['lightness_p85']=gate85.run(i)
    if r['check']['lightness_p85'].get('flag'): flag.append(i)
F['updated']=now; F['note_v3']='FOR-QA-STILLS-30-7: %d stills made again in code (--v3), $0; %d more left out. check.lightness_p85 is new on every row: the lit side against the SKU photo, flag above 10 L.'%(len(C),len(OUT)); wr(MP,F)
while len(C)%4: C.append(np.full_like(C[0],255))
cv2.imwrite(A+'sheets/stills-30-7.jpg',np.vstack([np.hstack(C[a:a+4]) for a in range(0,len(C),4)]),[1,90])
P=REPO+'status/stills-missing-2026-12-30.json'; T=json.load(open(P)); by={}
for r in F['stills']:
    if r.get('version')==3: by[r['previous']['layer']]=r
    elif r['still'][10:] in OUT: by[r['layer']]=r
n=0
for x in T['items']:
    r=by.get(x.get('still'))
    if not r: continue
    n+=1
    if 'left_out' in r: x.update(plan='left out',why=r['left_out'])
    else: x.update(still=r['layer'],batch=7)
wr(P,T); V=REPO+'status/render-fb148-verdicts.json'; v=json.load(open(V))
v['FOR-QA-STILLS-30-7']=dict(note='Third pass, $0, code only, after docs/qa/stills30-c-2026-12-30.md: 7 stills as --v3. 2 left out after two tries. Rows: manifest.json, "version": 3. The colour gate now also sets the 85th percentile of lightness beside the SKU photo (scripts/render/stills30/gate85.py, check.lightness_p85).',sheet=D+'sheets/stills-30-7.jpg',manifest=D+'manifest.json',stills=[r['still']+'--v3' for r in F['stills'] if r.get('version')==3],left_out=OUT); wr(V,v); print(n,'items',v['FOR-QA-STILLS-30-7']['stills'],'flags',flag)
