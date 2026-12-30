import sys,os,json,hashlib,datetime; S=os.environ.get('W_STILLS30','/tmp/claude-0/s/413234451779/scratchpad/stills').rstrip('/')+'/'; sys.path.insert(0,S)
import numpy as np,cv2,gate2,gate85
REPO='/home/user/homedesign-app/'; D='assets/renders/stills-2026-12-30/'; A=REPO+D; KEY='FOR-QA-STILLS-30-8'; now=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
src=open(S+'gate.py').read(); exec(src[src.index('lab=lambda'):src.index('def em(')])
def wr(p,o): json.dump(o,open(p+'.tmp8','w'),indent=1,ensure_ascii=False); os.replace(p+'.tmp8',p)
NOTE={'x-pumpkin':'every rib runs to the outline and is cut there, both sides alike, lines thin toward the ring and the sides, no line at the outline itself, the lower edge in the colour of the cloth. A 1 px break in some lines at half height, seen from x2','octagon-tray':'lighter, less red: L 53, lit side 66, a 18.5, b 26, dark stripes about 35; new shadow','x-wood-pegs':'the pale notch at the tips is gone; the top edge near the tip is a little lighter than the body','x-pad-ricewhite':'front face L 85, top 96; one shadow along the whole lower edge','speckled-dish':'lit side 6 L darker, the rim brown instead of orange; new shadow'}
G=json.load(open(S+'gate.json')); G2=gate2.run(list(NOTE),quiet=True); MP=A+'manifest.json'; F=json.load(open(MP)); C=[]; flag=[]; old={}
for r in F['stills']:
    i=r['still'][10:]
    if i in NOTE:
        assert r.get('batch')!=8; n=(r.get('version') or 1)+1; f=D+f'stills/still-s30-{i}--v{n}.webp'; assert not os.path.exists(REPO+f); old[r['layer']]=r; im=cv2.imread(S+f'out/{i}.png'); q=json.load(open(S+f'out/{i}.json')); g=G[i]
        r['previous']=dict(layer=r['layer'],sha256=r['sha256'],post=r['post'],note=r.get('note'),left_out=r.pop('left_out',None),previous=r.get('previous')); r.pop('on_site_allowed',None); cv2.imwrite(REPO+f,im,[cv2.IMWRITE_WEBP_QUALITY,90])
        m=cv2.erode((cv2.imread(S+f'out/{i}-mask.png',0)>127).astype(np.uint8),np.ones((7,7),np.uint8))>0; c=main(lab(im)[m])
        r.update(layer=f,sha256=hashlib.sha256(open(REPO+f,'rb').read()).hexdigest(),batch=8,version=n,post=dict(tool='scripts/render/stills30/cutfix.py',recipe=f"cutops4.py F['{i}']"),note=NOTE[i],status=f'waits on QA ({KEY}); HD_PUBLIC=0')
        r['check'].update(supplier_pixels=dict(verdict=g['pix'],photos=g['photos'],inliers=g['inl'],ncc=g['ncc']),backdrop_lab=q['bg'],height_over_width_seen=q['hw'],fill=q['fill'],centre=q['centre'],shadow_right_left=q['shadow_R_L'],lab=[round(float(v),1) for v in c],proportion=dict(seen=G2[i]['seen'],card_range=G2[i]['card_range']),backdrop_patch_px=G2[i]['backdrop']['light']); r['check'].pop('colour',None)
        a=r['check'].get('against_sku_photo')
        if a: s=a['sku_lab']; a.update(dL=round(float(c[0]-s[0]),1),da=round(float(c[1]-s[1]),1),db=round(float(c[2]-s[2]),1))
        t=np.full((338,320,3),255,np.uint8); t[:320]=cv2.resize(im,(320,320),interpolation=cv2.INTER_AREA); cv2.putText(t,i,(3,333),0,.42,(40,40,40),1,16); C.append(t)
    if 'left_out' in r: continue
    r['check']['lightness_p85']=gate85.run(i)
    if r['check']['lightness_p85'].get('flag'): flag.append(i)
F['updated']=now; F['note_v8']=f'{KEY}: {len(C)} stills made again in code, $0. check.lightness_p85 is measured again on every row: the product area of the SKU photo only, skipped where it cannot be cut out.'; wr(MP,F)
while len(C)%3: C.append(np.full_like(C[0],255))
cv2.imwrite(A+'sheets/stills-30-8.jpg',np.vstack([np.hstack(C[a:a+3]) for a in range(0,len(C),3)]),[1,90])
P=REPO+'status/stills-missing-2026-12-30.json'; T=json.load(open(P)); n=0
for x in T['items']:
    r=old.get(x.get('still'))
    if r: n+=1; x.update(still=r['layer'],batch=8,plan=r['plan']); x.pop('why',None)
wr(P,T); V=REPO+'status/render-fb148-verdicts.json'; v=json.load(open(V)); ids=[os.path.basename(r['layer'])[:-5] for r in F['stills'] if r.get('batch')==8]
v[KEY]=dict(note='Fourth pass, $0, code only, after docs/qa/stills30-d-2026-12-30.md. Rows: manifest.json, "batch": 8.',sheet=D+'sheets/stills-30-8.jpg',manifest=D+'manifest.json',stills=ids,p85_flags=flag); wr(V,v); print(n,ids,flag,[r['still'] for r in F['stills'] if 'left_out' in r])
