"""cutout.py: our own still as a cut-out (GrabCut in Lab against the backdrop), RGBA in work/cut-<id>.png"""
import sys,os,cv2,numpy as np
W=os.environ.get('W164','/tmp/claude-0/s/413234451779/scratchpad/fb164a/')
E=lambda n:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n))
SRC={'D-4':'D-4-t2','D-16':'D-16-t2','B-3':'B-3-t2','B-4':'B-4-t2','D-11':'D-11-t2'}
def seg(im,grow=12,th=9,it=6,holes=True):
    """product mask: far from the backdrop's own field in Lab chroma or texture, then GrabCut; cast shadow is smooth and of the backdrop hue"""
    L=cv2.cvtColor(np.float32(im)/255,cv2.COLOR_BGR2LAB); h,w=L.shape[:2]; yy,xx=np.mgrid[-1:1:h*1j,-1:1:w*1j]; e=np.minimum(np.minimum(np.arange(w)[None],w-1-np.arange(w)[None]),np.minimum(np.arange(h)[:,None],h-1-np.arange(h)[:,None]))
    B=np.stack([np.ones_like(xx),xx,yy,xx*yy,xx*xx,yy*yy],-1); m=e<.05*w; C=[np.linalg.lstsq(B[m],L[...,c][m],rcond=None)[0] for c in range(3)]; bg=np.stack([B@c for c in C],-1); d=L-bg
    hp=cv2.GaussianBlur(np.abs(L[...,0]-cv2.GaussianBlur(L[...,0],(0,0),3)),(0,0),2.5); ch=np.hypot(d[...,1],d[...,2]); sc=np.maximum(np.maximum(ch*1.3,hp*6),np.maximum(-d[...,0]*.33,d[...,0]*2.5)); s=cv2.GaussianBlur(sc.astype(np.float32),(0,0),1.5)
    k=(s>th).astype(np.uint8); k=cv2.morphologyEx(cv2.morphologyEx(k,cv2.MORPH_CLOSE,E(11)),cv2.MORPH_OPEN,E(7)); n,l,t,_=cv2.connectedComponentsWithStats(k); k=np.isin(l,[z for z in range(1,n) if t[z,4]>.03*t[1:,4].max()]).astype(np.uint8)
    g=np.full((h,w),cv2.GC_BGD,np.uint8); g[cv2.dilate(k,E(2*grow+1))>0]=cv2.GC_PR_BGD; g[k>0]=cv2.GC_PR_FGD; g[cv2.erode(k,E(2*grow+1))>0]=cv2.GC_FGD
    f=np.dstack([L[...,0]*1.2,128+4*d[...,1],128+3*d[...,2]]).clip(0,255).astype(np.uint8); cv2.grabCut(f,g,None,np.zeros((1,65)),np.zeros((1,65)),it,cv2.GC_INIT_WITH_MASK); q=((g==1)|(g==3)).astype(np.uint8)
    q=cv2.morphologyEx(cv2.morphologyEx(q,cv2.MORPH_OPEN,E(3)),cv2.MORPH_CLOSE,E(5)); n,l,t,_=cv2.connectedComponentsWithStats(q); q=np.isin(l,[z for z in range(1,n) if t[z,4]>.02*t[1:,4].max()]).astype(np.uint8)
    return q
def rgba(im,m):
    a=cv2.GaussianBlur(cv2.erode(m,E(3)).astype(np.float32),(0,0),.9); inn=cv2.erode(m,E(5))>0; _,lb=cv2.distanceTransformWithLabels((~inn).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); y,x=np.nonzero(inn); ix=np.zeros(lb.max()+1,np.int64); ix[lb[y,x]]=np.arange(len(y)); q=ix[lb]; c=np.where(inn[...,None],im,im[y[q],x[q]]); return np.dstack([c,np.uint8(a*255+.5)])
if __name__=='__main__':
    ids=sys.argv[1:] or "D-1 D-2 D-3 D-4 D-5 D-7 D-8 D-9 D-10 D-11 D-13 D-16 B-1 B-2 B-3 B-4 B-5 B-6 L-1 L-4 L-7".split(); T=[]
    for i in ids:
        im=cv2.imread(W+f'raw/{SRC.get(i,i)}.png'); m=seg(im); cv2.imwrite(W+f'work/cut-{i}.png',rgba(im,m)); o=im.copy(); cv2.drawContours(o,cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)[0],-1,(0,0,255),2); T.append(cv2.resize(o,(400,400),interpolation=cv2.INTER_AREA)); cv2.putText(T[-1],i,(5,22),0,.7,(255,0,0),2)
    while len(T)%6: T.append(np.zeros((400,400,3),np.uint8))
    cv2.imwrite(W+'v/seg.jpg',np.vstack([np.hstack(T[k:k+6]) for k in range(0,len(T),6)]))
