import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__))))
from jobs import *
import wheel_color as WC
from functools import lru_cache
OUT=W_+'out/'
def opt_of(c,layer): return (row.get(layer) or {}).get('option')
@lru_cache(1)
def frame(fr):
    m=json.load(open(R+'site/tools/tour/fb148/%s.manifest.json'%fr)); base=WC.plate(m)
    rows=sorted(m['layers'],key=lambda r:r['z']); its=[(WC.read(r['layer']),WC.read(r['shadow'])) for r in rows]
    lg=[(l.get('slot'),WC.read(l['file'])) for l in (m.get('light') or [])]
    return m,base,rows,its,lg
def cardof(x): return (x.get('products') or [{}])[0].get('card_id') or x.get('product')
@lru_cache(None)
def mc(p):
    L=WC.read(p); b=crop_of(L,.1); L=L[b[1]:b[3],b[0]:b[2]]; return WC.main_colour(L[...,:3],WC.core(L))

def meas(c,op,layer):
    """SKU colour only when it is measured (not a colour-name hex)"""
    l,n=srclab(c,op,layer)
    if l is None or '(name)' in str(n): return None
    return l
def K_of(fr,slot):
    """light at the slot: layer main colour over SKU colour; the wheel's own layers first, then the frame's textiles"""
    m,base,rows,its,lg=frame(fr); own=[];oth=[]
    for r in rows:
        w=m['wheels'].get(r['slot']); xs=list(w['sets'].values()) if w else [r]
        for x in xs:
            c=cardof(x)
            if c not in cards: continue
            t=meas(c,opt_of(c,x['layer']),x['layer'])
            if t is None: continue
            if r['slot']!=slot and not any(k in r['slot'] for k in('bed','pillow','cush','throw','curtain','towel','mat')): continue
            q=WC.lab_lin(mc(x['layer']))/WC.lab_lin(t)
            (own if r['slot']==slot else oth).append((q,c[:40]))
    return own,oth
def make(job,k=None,gamma=None):
    fr,slot,src,opt,col=job; m,base,rows,its,lg=frame(fr); st=fr.split('.')[1]
    w=m['wheels'].get(slot); xs=list(w['sets'].values()) if w else [r for r in rows if r['slot']==slot]
    s=[x for x in xs if cardof(x)==src and (opt is None or opt.lower() in json.dumps(opt_of(src,x['layer']) or {}).lower())]
    if len(s)!=1: raise SystemExit(('source',job,len(s),[ (cardof(x),opt_of(src,x['layer'])) for x in xs]))
    s=s[0]; L=WC.read(s['layer']); S=WC.read(s['shadow']); i=[r['slot'] for r in rows].index(slot)
    Lf,Sf=L,S; bx=crop_of(L,.1); sl=(slice(bx[1],bx[3]),slice(bx[0],bx[2]))
    under=WC.compose(base[sl],[(a[sl],b[sl]) for a,b in its[:i]]+[(np.zeros_like(L[sl]),S[sl])])
    L,S=L[sl],S[sl]
    e=next(x for x in E[famkey(src)] if x['name']==col); t=WC.lab_lin(tl(e))
    cur=mc(s['layer']); wt=mask_of(s['layer'],L,under,cur,bx); M=(wt>.95)&(L[...,3]>250)
    if M.sum()>800: cur=WC.main_colour(L[...,:3],M)
    own,oth=K_of(fr,slot)
    ms=meas(src,opt_of(src,s['layer']),s['layer'])
    lt=[q for q,_ in own+oth]; 
    k=k or next((v for (f_,s_),v in KO.items() if f_==fr and s_==slot),None)
    if k is not None: Y=float(k)
    elif ms is not None and k is None: Y=float((WC.lab_lin(cur)/WC.lab_lin(ms))@WC.YW)
    elif own: Y=float(np.median([q@WC.YW for q,_ in own]))
    else: Y=float(np.median([q@WC.YW for q,_ in oth])) if oth else .75
    if ms is not None and k is None: Y=float((WC.lab_lin(cur)@WC.YW)/(WC.lab_lin(ms)@WC.YW)) if k is None else Y
    Yk=float(np.clip(Y,.4,1.05)); ch=np.median([q/(q@WC.YW) for q in lt],0) if lt else np.ones(3); tw=float(np.clip(1-ch[0]/max(ch[2],1e-3),0,.22)); ch=np.array([1-.75*tw,1.,1+.6*tw])   # the warmth of the room's light, on the yellow axis only (a render's own pink or green cast is not carried over)
    Q=Yk*ch
    if any(q in s['layer'] for q in MEND):      # holes in the cut filled; the torn, scaly border of the shade softened (the median takes the scales, the edge of the light stays)
        A=L[...,3]; Ac=cv2.morphologyEx(A,cv2.MORPH_CLOSE,np.ones((17,17),np.uint8)); hole=((Ac>200)&(A<200)).astype(np.uint8)
        inn0=cv2.erode((A>250).astype(np.uint8),np.ones((9,9),np.uint8)); _,ix=cv2.distanceTransformWithLabels(1-inn0,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
        yy,xx=np.nonzero(inn0); tb=np.zeros((ix.max()+1,3),np.uint8); tb[ix[yy,xx]]=L[yy,xx,:3]; bad=(A<250)|(cv2.dilate(hole,np.ones((9,9),np.uint8))>0)
        c3=np.where(bad[...,None],tb[ix],L[...,:3]).astype(np.uint8)      # a hole takes the colour of the nearest cloth
        sft=c3
        for _ in range(3): sft=cv2.medianBlur(sft,13)
        sft=cv2.GaussianBlur(sft,(0,0),3).astype(np.float32); rng=np.random.default_rng(7); sft+=cv2.GaussianBlur(rng.normal(0,1,sft.shape[:2]).astype(np.float32),(0,0),.7)[...,None]*4
        inn=cv2.GaussianBlur((cv2.distanceTransform((Ac>200).astype(np.uint8),cv2.DIST_L2,5)>9).astype(np.float32),(0,0),3)[...,None]
        L=np.dstack([np.clip(c3*(1-inn)+sft*inn,0,255).astype(np.uint8),Ac]); L[Ac==0]=0
        import fb148_edge as ED; L=ED.smooth_alpha(L,sigma=2); wt=np.where(L[...,3]>0,1.0,0); M=L[...,3]>250
    if any(q in s['layer'] for q in SMOOTH):
        import fb148_edge as ED; L=ED.smooth_alpha(L,sigma=2); wt=mask_smooth(wt,L); M=(wt>.95)&(L[...,3]>250)
    N,g,cl=WC.dye(L,WC.lab_lin(cur),t*Q,wt,gamma)
    got=WC.main_colour(N[...,:3],M if M.sum()>800 else WC.core(N)); Nf=Lf.copy(); Nf[sl]=N; Wf=np.zeros(Lf.shape[:2]); Wf[sl]=wt; want=WC.lin_lab(t*Q)
    return dict(job=job,src=s,L=Lf,S=Sf,N=Nf,w=Wf,e=e,cur=cur,got=got,want=want,Q=Q,g=g,clip=cl,own=[(n,np.round(q,2).tolist()) for q,n in own],oth=[(n,np.round(float(q@WC.YW),2)) for q,n in oth],i=i,xs=xs)
SMOOTH=[];MEND=[];POLY={};EXC={};INC={};TOL={};KO={}
import os
if os.path.exists(R+'scripts/render/wheel_color_2026_12_29/hints.py'): exec(open(R+'scripts/render/wheel_color_2026_12_29/hints.py').read())
_mc={}
def mask_smooth(w,L): return np.where(L[...,3]>0,np.maximum(w,cv2.dilate(w.astype(np.float32),np.ones((9,9),np.uint8))*(L[...,3]<255)),0)
def hint(D,p): return next((v for k,v in D.items() if k in p),None)
def mask_of(p,L,under,cur,bx):
    if p not in _mc:
        sh=lambda P:[[[x-bx[0],y-bx[1]] for x,y in q] for q in (P or [])]
        _mc[p]=WC.product_mask(L,under,cur,sh(hint(EXC,p)),sh(hint(INC,p)),hint(TOL,p) or 1.0,(lambda o:(sh(o[0]),o[1],o[2]) if o else None)(hint(POLY,p)))
    return _mc[p]
def crop_of(L,pad=.35,mn=300):
    ys,xs=np.nonzero(L[...,3]>20); x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max(); p=int(max(60,pad*max(x1-x0,y1-y0)*.5))
    return max(0,x0-p),max(0,y0-p),min(L.shape[1],x1+p),min(L.shape[0],y1+p)
def scene(fr,i,LS,b=None):
    m,base,rows,its,lg=frame(fr); it=list(its); it[i]=LS; slot=rows[i]['slot']
    x0,y0,x1,y1=b; sl=(slice(y0,y1),slice(x0,x1)); return WC.compose(base[sl],[(a[sl],c[sl]) for a,c in it],[g[sl] for _,g in lg])
if __name__=='__main__':
    sel=[int(x) for x in sys.argv[2].split(',')] if len(sys.argv)>2 and sys.argv[2]!='all' else range(len(J))
    for n in sel:
        r=make(J[n]); fr,slot=J[n][:2]
        x0,y0,x1,y1=crop_of(r['L']); ims=[]
        for tag,LS in (('before',(r['L'],r['S'])),('after '+J[n][4],(r['N'],r['S']))):
            c=scene(fr,r['i'],LS,(x0,y0,x1,y1)); c=cv2.resize(c,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC); 
            f=min(1,1000/c.shape[1],900/c.shape[0]); c=cv2.resize(c,None,fx=f,fy=f,interpolation=cv2.INTER_AREA); cv2.putText(c,tag,(8,24),0,.7,(0,0,255),2); ims.append(c)
        mk=scene(fr,r['i'],(r['L'],r['S']),(x0,y0,x1,y1)); wv=r['w'][y0:y1,x0:x1]; mk=np.where(((wv>.5)&True)[...,None],mk,mk//3+np.array([90,0,60],np.uint8)); mk=cv2.resize(mk.astype(np.uint8),(ims[0].shape[1],ims[0].shape[0])); ims.append(mk)
        sw=np.zeros((ims[0].shape[0],60,3),np.uint8); sw[:]=cv2.cvtColor(np.float32(tl(r['e']))[None,None],cv2.COLOR_LAB2BGR)[0,0]*255
        cv2.imwrite(OUT+'p%02d.jpg'%n,np.hstack(ims+[sw]),[1,88])
        print(n,fr,slot,J[n][2][:30],J[n][4],'cur',r['cur'].round(0),'want',r['want'].round(0),'got',r['got'].round(0),'g',r['g'],'clip',r['clip'],'K',r['Q'].round(2),r['own'],r['oth'][:4])
