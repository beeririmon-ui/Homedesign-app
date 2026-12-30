"""lib.py ($0): crop() composes a part of a frame with any options picked."""
from state import *
import cv2,numpy as np
cv2.setNumThreads(4)
W,H=2720,1530
lab=lambda i:cv2.cvtColor(np.float32(i)[...,:3]/255,cv2.COLOR_BGR2LAB)
bgr=lambda q:np.clip(cv2.cvtColor(np.float32(q),cv2.COLOR_LAB2BGR)*255,0,255)
blur=lambda a,s:cv2.GaussianBlur(np.float32(a),(0,0),s)
def rd(p):
    p=p if p.startswith('/') else REPO+'/'+p
    i=cv2.imread(p,-1)
    if i is None: raise FileNotFoundError(p)
    return i
ST=load();_c={}
def crop(f,box,pick={}, skip=()):
    """picture of frame f inside box; pick={slot:(layer,shadow) or key or None}"""
    st=ST[f];x0,y0,x1,y1=box
    k=('plate',f)
    if k not in _c:
        i=rd(st['plate'])[...,:3]
        _c[k]=i if i.shape[:2]==(H,W) else cv2.resize(i,(W,H),interpolation=cv2.INTER_LANCZOS4)
    o=_c[k][y0:y1,x0:x1].astype(np.float32)
    for s,q in sorted(st['slots'].items(),key=lambda t:t[1]['z']):
        if s in skip: continue
        p=pick.get(s)
        if p is None or isinstance(p,str):
            c=[x for x in q['opts'] if (x['key']==p if p else x['default'])]
            if not c: continue
            p=(c[0]['layer'],c[0].get('shadow'))
        L=rd(p[0]) if isinstance(p[0],str) else p[0]
        S=(rd(p[1]) if isinstance(p[1],str) else p[1]) if p[1] is not None else None
        if S is not None:
            S=S[y0:y1,x0:x1].astype(np.float32)/255
            if S.ndim==3 and S.shape[2]==4: S=S[...,:3]
            o=o*(S[...,None] if S.ndim==2 else S)
        L=L[y0:y1,x0:x1].astype(np.float32);a=L[...,3:]/255
        o=L[...,:3]*a+o*(1-a)
    return np.clip(o+.5,0,255).astype(np.uint8)
def bb(L,p=30,t=20):
    ys,xs=np.nonzero(L[...,3]>t);return max(xs.min()-p,0),max(ys.min()-p,0),min(xs.max()+p,W),min(ys.max()+p,H)
def tile(im,w,h,txt=''):
    k=min(w/im.shape[1],h/im.shape[0]);i=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC)
    o=np.zeros((h+16,w,3),np.uint8);o[16:16+i.shape[0],:i.shape[1]]=i;cv2.putText(o,txt,(3,12),0,.4,(255,255,255),1);return o
def sheet(T,n,f):
    while len(T)%n: T.append(np.zeros_like(T[0]))
    cv2.imwrite(f,np.vstack([np.hstack(T[i:i+n]) for i in range(0,len(T),n)]),[1,90])
