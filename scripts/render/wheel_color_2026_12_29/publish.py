from run import *
import datetime, shutil
B='assets/renders/wheel-color-2026-12-29/'
ST='assets/renders/fb122-post-fade-2026-12-19/R-'; F8='assets/renders/fb148-2026-12-25/stills/still-'
CU_='cushions-aliexpress'
OWN={ # (card part, colour) -> an approved still of this very colour
 (CU_,'linen'):F8+'new-studio-still-cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master-color-linen-1pcs-size-30x50.webp',(CU_,'pea green'):F8+'f150-sage-lumbar.webp',
 ('muslin-6','matcha green'):ST+'modern-country-master-studio-still-bench-throw-4.webp',('muslin-6','beige'):ST+'nordic-boy-studio-still-bedspread-6.webp',
 ('waffle-gauze','linen brown'):ST+'boho-girl-studio-still-bedspread-1.webp',('waffle-gauze','green'):ST+'boho-boy-studio-still-bedspread-10.webp',
 ('openwork','turmeric'):ST+'boho-master-studio-still-bench-throw-1.webp',('pillowcase-cj-pure','hay green'):ST+'boho-boy-studio-still-pillowcase-3.webp',
 ('six-layer-gauze','light yellow'):ST+'modern-country-boy-studio-still-bedspread-9.webp',('waffle-blanket-200','dark green'):ST+'modern-country-master-studio-still-throw-8.webp',
 ('waffle-blanket-200','light grey'):ST+'nordic-master-studio-still-throw-5.webp'}
DYE={(CU_,'ivory'):OWN[(CU_,'linen')],('hand-towel','linen'):F8+'new-studio-still-hand-towel-aliexpress-pure-linen-towel-38x55-color-caramel.webp',('hand-towel','terracotta'):F8+'new-studio-still-hand-towel-aliexpress-pure-linen-towel-38x55-color-caramel.webp',
 ('waffle-gauze','coffee'):ST+'boho-girl-studio-still-bedspread-1.webp',('storage-basket','light grey'):ST+'nordic-bath-studio-still-storage-basket-1.webp',('storage-basket','dark grey'):ST+'nordic-bath-studio-still-storage-basket-1.webp',
 ('bath-mat','frame beige'):F8+'qa-mat.webp',('grid-gauze','white'):ST+'modern-country-boy-studio-still-bedspread-1.webp',('cotton-waffle-blanket-150','khaki'):'assets/renders/fb123-post-2026-12-19/R-nordic-hall-studio-still-bench-throw-1.webp'}
def pick(D,src,col): return next((v for (a,c),v in D.items() if a in src and c==col),None)
def smask(im):
    s=cv2.resize(im,(640,640),interpolation=cv2.INTER_AREA); bg=np.median(np.concatenate([WC.lab(s)[:20].reshape(-1,3),WC.lab(s)[-20:].reshape(-1,3)]),0)
    g=np.zeros((640,640),np.uint8); cv2.grabCut(s,g,(20,20,600,600),np.zeros((1,65)),np.zeros((1,65)),6,cv2.GC_INIT_WITH_RECT)
    a=((g==1)|(g==3)).astype(np.uint8); n,l,st_,_=cv2.connectedComponentsWithStats(a); a=np.isin(l,1+np.nonzero(st_[1:,4]>.08*st_[1:,4].max())[0]).astype(np.uint8)
    a=cv2.morphologyEx(a,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    return cv2.GaussianBlur((cv2.resize(a.astype(np.float32),im.shape[1::-1],interpolation=cv2.INTER_LINEAR)>.5).astype(np.float32),(0,0),1.1)
def still(src,col,e):
    o=pick(OWN,src,col); t=tl(e)
    if o:
        im=WC.read(o)[...,:3]; w=smask(im); mm=WC.main_colour(im,w>.98)
        return dict(file=o,how='an approved still of this colour, not touched',main_lab=mm.round(1).tolist(),dE_sku=round(float(np.linalg.norm(mm-t)),1))
    s=pick(DYE,src,col); im=WC.read(s)[...,:3]; w=smask(im)
    P=hint(SPOLY,s)
    if P:
        k=im.shape[0]/100; p=[[(x*k,y*k) for x,y in P]]; un=np.full(im.shape,np.median(im[:20].reshape(-1,3),0),np.uint8); m=np.zeros(im.shape[:2],np.uint8); cv2.fillPoly(m,[np.array(p[0],np.int32)],1)
        L4=np.dstack([im,np.full(im.shape[:2],255,np.uint8)]); w=WC.product_mask(L4,un,WC.main_colour(im,cv2.erode(m,np.ones((9,9),np.uint8))>0),outline=(p,int((.4 if 'basket' in s else 1.2)*k),int((.2 if 'basket' in s else .8)*k)))
    cur=WC.main_colour(im,w>.98)
    N,g,_=WC.dye(np.dstack([im,np.full(im.shape[:2],255,np.uint8)]),WC.lab_lin(cur),WC.lab_lin(t),w); N=N[...,:3]
    f=B+'stills/'+re.sub(r'[^a-z0-9]+','-',src)+'--'+col.replace(' ','-')+'.webp'
    os.makedirs(R+B+'stills',exist_ok=True); cv2.imwrite(R+f,N,[cv2.IMWRITE_WEBP_QUALITY,92]); mm=WC.main_colour(N,w>.98)
    return dict(file=f,how='dyed in code from '+s,main_lab=mm.round(1).tolist(),dE_sku=round(float(np.linalg.norm(mm-t)),1))
SPOLY={}
if os.path.exists(R+'scripts/render/wheel_color_2026_12_29/still_hints.py'): exec(open(R+'scripts/render/wheel_color_2026_12_29/still_hints.py').read())
NOTE={('girl.modern-country','bedspread','light yellow'):'a faint yellow tint on the posts of the bed end, where the blanket shows between them',('boy.modern-country','bedspread','white'):'through the handle of the toy basket a piece of the sage blanket still shows: it is baked in the basket layer'}
NOT=[dict(what='pendant ivory -> brown (modern-country boy, girl, work)',why='a lit shade: the colour of the cloth changes the light it gives'),dict(what='waffle gauze white (mediterranean girl)',why='torn pieces of the source layer at the bed post stand out on white'),dict(what='waffle 150x200 khaki (nordic hall H0)',why='the source layer is badly cut (a white spur above the fold)'),dict(what='muslin fringe flax brown, clay (boho work)',why='flax reads cool grey in the golden light; clay is too close to the pecan'),dict(what='waffle blanket light grey (nordic work)',why='dE 9 in the room from the light gray throw already there'),dict(what='linen cushion (modern-country master, japandi boy), white ruffle pillowcase (modern-country girl)',why='dE under 10 in the room from an option already there'),dict(what='most axis hexes of the cards',why='they are the name dictionary of scripts/sourcing/options.py, not a measure (against the measured dominant_hex: median dE 8.5, a quarter over 19)'),dict(what='prints, stripes, reactive glaze, wood, stone, straw, rattan, bamboo',why='the colour is the material or the pattern')]
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='stills':
        seen={}
        for f,s,src,o,c in J:
            k=(src,c)
            if k in seen: continue
            e=next(x for x in E[famkey(src)] if x['name']==c); seen[k]=still(src,c,e); print(k,seen[k])
        ims=[]
        for k,v in seen.items():
            i=cv2.resize(WC.read(v['file'])[...,:3],(330,330),interpolation=cv2.INTER_AREA); e=next(x for x in E[famkey(k[0])] if x['name']==k[1]); i[:,-30:]=cv2.cvtColor(np.float32(tl(e))[None,None],cv2.COLOR_LAB2BGR)[0,0]*255
            cv2.putText(i,('DYED ' if 'dyed' in v['how'] else '')+k[1],(6,20),0,.6,(0,0,255),2); ims.append(i)
        while len(ims)%5: ims.append(np.zeros_like(ims[0]))
        cv2.imwrite(OUT+'stills.jpg',np.vstack([np.hstack(ims[i:i+5]) for i in range(0,len(ims),5)]),[1,88])
        raise SystemExit
    now=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
    man={};recs=[];scache={};shots=collections.defaultdict(list)
    for n,(fr,slot,src,opt,col) in sorted(enumerate(J),key=lambda x:x[1][0]):
        r=make(J[n]); m,base,rows,its,lg=frame(fr); st=fr.split('.')[1]; e=r['e']; t=tl(e)
        tour=json.load(open(R+'site/tools/tour/%s.json'%fr)); fold,F_=re.search(r'fb148-2026-12-25/([^/]+)/manifest-wheels-fb148-(.+)\.json',tour['fb148']).groups()
        sk=sku_for(e,src)[0]; known=(sk.get('stock') or 0)>0; card=cards[src]
        name=src+'--wc-'+col.replace(' ','-'); LR,SR='layers/%s/%s/%s.png'%(F_,slot,name),'shadows/%s/%s/%s.png'%(F_,slot,name)
        for q in (LR,SR): os.makedirs(os.path.dirname(R+B+fold+'/'+q),exist_ok=True)
        cv2.imwrite(R+B+fold+'/'+LR,r['N'],[cv2.IMWRITE_PNG_COMPRESSION,9]); shutil.copy(R+r['src']['shadow'],R+B+fold+'/'+SR)
        # gates on what was written
        N=WC.read(B+fold+'/'+LR); S=WC.read(B+fold+'/'+SR); g=WC.gates(slot,N,S); d0=its[r['i']]
        full=(0,0,m['canvas'][0],m['canvas'][1]); A=scene(fr,r['i'],d0,full); C=scene(fr,r['i'],(N,S),full)
        reg=(N[...,3]>0)|(S.reshape(S.shape[0],S.shape[1],-1).min(2)<255)|(d0[0][...,3]>0)|(d0[1].reshape(S.shape[0],S.shape[1],-1).min(2)<255)
        rnd=int(((A!=C).any(2)&~reg).sum()); same_a=bool((N[...,3]==r['L'][...,3]).all()) or any(q_ in r['src']['layer'] for q_ in SMOOTH+MEND)
        sg=WC.gates(slot,r['L'],r['S'])
        lit=WC.lin_lab(WC.lab_lin(r['got'])/r['Q']); de=round(float(np.linalg.norm(lit-t)),1)
        room=[round(float(np.linalg.norm(r['got']-mc(x['layer']))),1) for x in r['xs']]; sku=[round(float(np.linalg.norm(t-srclab(cardof(x),opt_of(cardof(x),x['layer']),x['layer'])[0])),1) for x in r['xs'] if cardof(x) in cards]
        kk=(src,col); scache[kk]=scache.get(kk) or still(src,col,e); sl=scache[kk]
        ys,xs_=np.nonzero(N[...,3]>127); bb=[int(xs_.min()),int(ys.min()),int(xs_.max()),int(ys.max())]
        ro=rows[r['i']]; v='pass' if known else 'hold'
        note=[x for x in [e['note'],NOTE.get((fr,slot,col))] if x]
        if not g['ok']: note.append('the edge gate fails as in the approved source layer')
        if any(q_ in r['src']['layer'] for q_ in SMOOTH+MEND): note.append('the source layer was mended in code before the dye (stepped edge, holes or a torn border of the shade)')
        if not known: note.append('no stock number for this CJ SKU in the repo: check before it goes on the site')
        elif sk['stock']<20: note.append('only %d in stock when the card was made'%sk['stock'])
        q=dict(slot=slot,product=src,card=card['_f'],option=dict(color=col),variant=name,sku=sk['id'],sku_values=sk['values'],stock=sk.get('stock'),layer=LR,shadow=SR,z=ro['z'],default=False,edge_gates=g,alpha_px=int((N[...,3]>0).sum()),alpha_255_px=int((N[...,3]==255).sum()),bbox_px=bb,
          source='dyed in code (scripts/render/wheel_color.py, $0) from '+r['src']['layer'],colour=dict(sku_hex=e['hex'],sku_hex_source=e['src'],sku_to_lab=t.round(1).tolist(),layer_from_lab=r['cur'].round(1).tolist(),layer_lab=r['got'].round(1).tolist(),room_light=r['Q'].round(3).tolist(),fold_gamma=r['g']),
          studio=sl['file'],style_score=e['scores'][st],hold=None if known else 'stock-unknown')
        k_=(fold,F_,known)
        M=man.setdefault(k_,dict(id='%s-%s-wheels-color%s'%(fold,F_,'' if known else '-hold'),frame=F_,room=m.get('room') or tour['room'],style=st,canvas=m['canvas'],plate=m['plate'],created=now,status='waits on QA (WHEEL-COLOR); HD_PUBLIC=0 only' if known else 'HOLD: the stock of these CJ SKUs is not known; not for the site',adds_to=tour['manifest'],compose='as in the tour manifest: the option takes the slot\'s row, at the same z',wheels={}))
        M['wheels'].setdefault(slot,[]).append(q)
        ok=rnd==0 and same_a and g['ok']>=sg['ok'] and de<=6 and min(room)>=10
        recs.append(dict(frame=fr,slot=slot,card_id=src,colour=col,sku=sk['id'],stock=sk.get('stock'),layer=B+fold+'/'+LR,source_layer=r['src']['layer'],verdict=('pass-with-note' if note else 'pass') if known and ok else ('hold' if ok else 'fail'),on_site_allowed=False,waits_on='qa-agent' if known else 'stock, then qa-agent',note='; '.join(note),
            gates=dict(rnd2_outside_px=rnd,alpha_same_as_source=same_a,edge=g,edge_source_ok=sg['ok'],dE76_sku_after_room_light=de,dE76_sku_to_other_options=sku,dE76_in_room_to_other_options=room,style_score=e['scores'][st]),studio=sl,hex=e['hex'],hex_source=e['src']))
        b=crop_of(r['L']); p=[]
        for LS in ((r['L'],r['S']),(N,S)):
            i=scene(fr,r['i'],LS,b); f=min(2,620/i.shape[1],440/i.shape[0]); p.append(cv2.resize(i,None,fx=f,fy=f,interpolation=cv2.INTER_AREA if f<1 else cv2.INTER_CUBIC))
        t_=cv2.resize(WC.read(sl['file'])[...,:3],(p[0].shape[0],)*2,interpolation=cv2.INTER_AREA); row_=np.hstack(p+[t_]); c=np.full((474,1700,3),245,np.uint8); row_=row_[:,:1700]; c[30:30+row_.shape[0],:row_.shape[1]]=row_
        cv2.putText(c,'%s / %s: before, after "%s" (%s), studio still. %s'%(fr,slot,col,sk['id'],'' if known else 'HOLD: stock unknown'),(6,21),0,.6,(20,20,20) if known else (0,0,200),1,cv2.LINE_AA); shots[st].append((not known,c))
        i=scene(fr,r['i'],(N,S),b); f=min(2,1500/i.shape[1]); cv2.imwrite(OUT+'x%02d.jpg'%n,cv2.resize(i,None,fx=f,fy=f,interpolation=cv2.INTER_CUBIC),[1,92])
        print(n,fr,slot,col,'rnd2',rnd,'gates',g['ok'],sg['ok'],'dE',de,'room',room,recs[-1]['verdict'],flush=True)
    for (fold,F_,kn),M in man.items(): json.dump(M,open(R+B+fold+'/manifest-wheels-color%s-%s.json'%('' if kn else '-hold',F_),'w'),indent=1,ensure_ascii=False)
    os.makedirs(R+B+'sheets',exist_ok=True)
    for st,L in shots.items():
        L=[c for _,c in sorted(L,key=lambda x:x[0])]; cv2.imwrite(R+B+'sheets/before-after-%s.jpg'%st,np.vstack(L),[1,85])
    add=collections.Counter((q['frame'],q['slot']) for q in recs if q['verdict'].startswith('pass')); ah=collections.Counter((q['frame'],q['slot']) for q in recs if q['verdict'] in('pass','pass-with-note','hold'))
    T={}
    for fr,s,o in W:
        if not any(x[1] for x in o): continue
        k0=len(o)
        for st in (fr.split('.')[1],'all'):
            d=T.setdefault(st,{x:collections.Counter() for x in('before','after_stock_known','after_with_hold')})
            for x,k in(('before',k0),('after_stock_known',k0+add[(fr,s)]),('after_with_hold',k0+ah[(fr,s)])): d[x]['4+' if k>=4 else str(k)]+=1
    json.dump({'id':'wheel-color-2026-12-29','date':'2026-12-29','by':'render-agent','usd':0,'count':dict(collections.Counter(q['verdict'] for q in recs)),'table':T,'table_note':'slots of the 38 tour frames of FB148 (site/tools/tour/fb148) with at least one card; a slot in two frames counts in each','FOR-QA-WHEEL-COLOR':[q for q in recs if q['verdict'].startswith('pass')],'held_stock_unknown':[q for q in recs if q['verdict']=='hold'],'failed':[q for q in recs if q['verdict']=='fail'],'not_dyed':NOT},open(R+'status/wheel-color-2026-12-29.json','w'),indent=1,ensure_ascii=False)
    print(json.dumps(T)); print(collections.Counter(q['verdict'] for q in recs))
