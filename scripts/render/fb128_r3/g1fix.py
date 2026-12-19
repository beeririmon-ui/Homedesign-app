"""g1fix.py <frame>: QA G1 in code ($0). Throw layers cut to the throw only (a colour class + GrabCut on the layer's own pixels),
their shadow kept to a 30 px contact ring; the bedding options filled under every upper textile's old support from the default
bedding (Lab mean/std transfer to the option, measured in a ring round the hole), so no default-duvet strip and no plate gap
shows in any bedding x throw x pillow combination. Starts from qa1/ (the QA'd files); writes layer.png / shadow.png; g1.json."""
import sys, os, json, cv2, numpy as np
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
SCR = os.environ['HD_SCRATCH']  # the FB128 scratch (images stay out of the repo)
import wheel_fb128 as W
from g1mask import throw_mask
fr=sys.argv[1]
c=W.load_cfg(f'{SCR}/fb128/{fr}/cfg.json')
q=lambda s,f: cv2.imread(os.path.join(W.sdir(c,s),'qa1',f),-1)
rec={}
m,info=throw_mask(c,'d-throw')
HC=int(os.environ.get('HCLOSE_'+fr,'0'))
if HC:   # the folded band: sun-lit waffle read as duvet bites its top edge; a horizontal closing inside the cut's own alpha
    A0=(q('d-throw','layer.png')[...,3]>127).astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((1,HC),np.uint8))&A0
    m=W.fill_holes(m)&A0
    info=dict(info,horizontal_close=HC)
throws=[k for k,v in c['steps'].items() if v['slot']=='throw']
for s in throws:
    if s=='d-throw' or c['steps'][s].get('recolour'):
        mm,inf=m,info
    else:
        mm,inf=throw_mask(c,s,wl=float(os.environ.get('WL_'+s.replace('-','_'),'0.35')))
    mb=os.environ.get('MINUS_'+fr+'_'+s.replace('-','_'))
    if mb:   # a documented hand box: a flap of the edit with stepped box edges, not the throw
        mm=mm.copy()
        for b in mb.split(';'):
            x0,y0,x1,y1=map(int,b.split(',')); mm[y0:y1,x0:x1]=0
        n_,lb_,st_,_=cv2.connectedComponentsWithStats(mm)
        if n_>1: mm=(lb_==1+int(np.argmax(st_[1:,cv2.CC_STAT_AREA]))).astype(np.uint8)
        inf=dict(inf,minus=mb)
    L=q(s,'layer.png').copy(); S=q(s,'shadow.png').copy()
    soft=np.clip(cv2.GaussianBlur(cv2.dilate(mm,np.ones((3,3),np.uint8)).astype(np.float32),(0,0),1.0),0,1)
    a0=L[...,3].astype(np.float32)
    L[...,3]=np.clip(a0*soft+0.5,0,255).astype(np.uint8)
    dist=cv2.distanceTransform(1-mm,cv2.DIST_L2,5)
    fade=np.clip(1-(dist-15)/15,0,1)
    S=np.clip(255-(255-S.astype(np.float32))*fade+0.5,0,255).astype(np.uint8)
    cv2.imwrite(os.path.join(W.sdir(c,s),'layer.png'),L); cv2.imwrite(os.path.join(W.sdir(c,s),'shadow.png'),S)
    rec[s]=dict(alpha_px_before=int((a0>0).sum()),alpha_px_after=int((L[...,3]>0).sum()),mask=inf,shadow='kept to 30 px of the throw')
# bedding options: fill under the upper textiles' old support
Ld=q('d-bedding','layer.png'); ad0=Ld[...,3].astype(np.float32)/255
up=np.zeros(ad0.shape,bool)
for k,v in list(c['steps'].items())+list(c['_dropped'].items()):
    if v['slot'] in ('throw','pillowcases','cushions') and os.path.exists(os.path.join(W.sdir(c,k),'qa1','layer.png')):
        up|=q(k,'layer.png')[...,3]>0
up=cv2.dilate(up.astype(np.uint8),np.ones((7,7),np.uint8))>0
for b in c['steps']['d-bedding'].get('zone',{}).get('minus',[]):   # the options' zone cuts (the bench box): the default bed shows there
    x0,y0,x1,y1=b
    if y0>0: up[y0:y1,x0:x1]=True
labD=W.lab(Ld[...,:3])
for s in [k for k,v in c['steps'].items() if v['slot']=='bedding' and v['kind']=='option']:
    L=q(s,'layer.png').copy(); ao=L[...,3].astype(np.float32)/255; ad=ad0.copy()
    H=up&(ao<0.98)&(ad>0)
    ring=(cv2.dilate(H.astype(np.uint8),np.ones((81,81),np.uint8))>0)&~H&(ao>0.98)&(ad>0.98)
    labO=W.lab(L[...,:3])
    mo,so=labO[ring].mean(0),labO[ring].std(0)+1e-3; md,sd=labD[ring].mean(0),labD[ring].std(0)+1e-3
    t=(labD-md)/sd*so+mo
    u8=np.dstack([t[...,0]*255/100,t[...,1]+128,t[...,2]+128])
    fill=cv2.cvtColor(np.clip(u8+0.5,0,255).astype(np.uint8),cv2.COLOR_LAB2BGR).astype(np.float32)
    # local gain (normalized convolution, sigma 35 px) from the pixels where both layers are opaque: the option's own light
    both=((ao>0.98)&(ad>0.98)).astype(np.float32)
    Do=Ld[...,:3].astype(np.float32)+1; Oo=L[...,:3].astype(np.float32)+1
    wb=cv2.GaussianBlur(both,(0,0),35)+1e-6
    gain=np.dstack([cv2.GaussianBlur(Oo[...,i]*both,(0,0),35)/cv2.GaussianBlur(Do[...,i]*both,(0,0),35).clip(1e-3) for i in range(3)])
    wb2=cv2.GaussianBlur(both,(0,0),120)+1e-6
    gain2=np.dstack([cv2.GaussianBlur(Oo[...,i]*both,(0,0),120)/cv2.GaussianBlur(Do[...,i]*both,(0,0),120).clip(1e-3) for i in range(3)])
    t_=np.clip((wb-0.005)/0.03,0,1)[...,None]
    g_=gain*t_+gain2*(1-t_)
    fill=np.where((wb2>0.002)[...,None],np.clip(Do*g_-1,0,255),fill)
    # the bench box (the options' zone cut, y >= 1100): the plate's own duvet hang behind the bench, matched to the option
    B=np.zeros(ad.shape,bool)
    if c.get('ids') and fr=='MB1':
        ids=cv2.imread(W.X(c['ids']+'.png'),-1); ids=ids[...,0] if ids.ndim==3 else ids
        nm=json.load(open(W.X(c['ids']+'.json')))
        bench=(ids==nm['fixed-bench']).astype(np.uint8)
        plate=W.canvas_of(c,c['plate']); labP=W.lab(plate)
        bw=np.median(labP[cv2.erode(bench,np.ones((15,15),np.uint8))>0],0)
        bed=np.isin(ids,[nm['fixed-bed'],nm['bedding']])
        dv=np.median(labP[bed&(np.arange(ad.shape[0])[:,None]<1100)&(ad>0.98)],0)
        closer=np.linalg.norm(labP-dv,axis=2)<np.linalg.norm(labP-bw,axis=2)
        for b in c['steps']['d-bedding']['zone'].get('minus',[]):
            x0,y0,x1,y1=b
            if y0>0:
                B[y0:y1,x0:x1]=True
        B&=bed&~(cv2.dilate(bench,np.ones((5,5),np.uint8))>0)&closer&(ao<0.98)
        B=cv2.morphologyEx(B.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5),np.uint8))>0
        tp=(labP-md)/sd*so+mo
        fp=cv2.cvtColor(np.clip(np.dstack([tp[...,0]*255/100,tp[...,1]+128,tp[...,2]+128])+0.5,0,255).astype(np.uint8),cv2.COLOR_LAB2BGR).astype(np.float32)
        fill=np.where(B[...,None],fp,fill)
        ad=np.where(B,np.clip(cv2.GaussianBlur(B.astype(np.float32),(0,0),0.8)*1.6,0,1),ad)
        H=H|B
    na=np.where(H,np.maximum(ao,ad),ao)
    rgb=np.where(H[...,None],(L[...,:3]*ao[...,None]+fill*(na-ao)[...,None])/np.maximum(na,1e-4)[...,None],L[...,:3])
    L[...,:3]=np.clip(rgb+0.5,0,255).astype(np.uint8); L[...,3]=np.clip(na*255+0.5,0,255).astype(np.uint8)
    cv2.imwrite(os.path.join(W.sdir(c,s),'layer.png'),L)
    rec[s]=dict(filled_px=int(H.sum()),bench_box_px=int(B.sum()),transfer=dict(opt_mean=np.round(mo,1).tolist(),def_mean=np.round(md,1).tolist()),
                how='default bedding pixels under the upper textiles\' old support, Lab mean/std matched to the option in an 80 px ring')
json.dump(rec,open(f'{SCR}/fb128/{fr}/g1.json','w'),indent=1)
print(json.dumps(rec)[:800])
