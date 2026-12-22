import sys, os, cv2, numpy as np
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCR = os.environ['HD_SCRATCH']  # the FB128 scratch (images stay out of the repo)
import wheel_fb128 as W
def throw_mask(c, s, src="qa1", wl=0.35, U=None):
    d=W.sdir(c,s)
    L=cv2.imread(os.path.join(d,src,'layer.png'),-1)
    U=W.under_of(c,'d-throw') if U is None else U
    a=L[...,3]/255.
    lab=W.lab(cv2.GaussianBlur(L[...,:3],(0,0),3))
    labU=W.lab(cv2.GaussianBlur(U,(0,0),3))
    dE=np.linalg.norm(lab-labU,axis=2)
    A=a>0.5
    fg=A&(dE>np.percentile(dE[A],60))
    bg=A&(dE<np.percentile(dE[A],12))
    mf=np.median(lab[fg],0); mb=np.median(lab[bg],0)
    # weight a*/b* more (hue of the throw vs the duvet), L less (sun stripes)
    wv=np.array([wl,1.5,1.5])
    df=np.linalg.norm((lab-mf)*wv,axis=2); db=np.linalg.norm((lab-mb)*wv,axis=2)
    # also: under-difference evidence
    score=(db-df)+0.25*(dE-np.median(dE[A]))
    m=(A&(score>0)).astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((9,9),np.uint8))
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((25,25),np.uint8))
    n,lb,st,_=cv2.connectedComponentsWithStats(m)
    if n>1: m=(lb==1+int(np.argmax(st[1:,cv2.CC_STAT_AREA]))).astype(np.uint8)
    m=W.fill_holes(m)&A.astype(np.uint8)
    # GrabCut on the layer's own pixels, seeded by the colour class (handles the shaded hang and the sun stripes)
    ys,xs=np.nonzero(A); y0,y1,x0,x1=max(ys.min()-10,0),ys.max()+10,max(xs.min()-10,0),xs.max()+10
    gc=np.full(A.shape,cv2.GC_BGD,np.uint8)
    gc[A]=cv2.GC_PR_BGD
    gc[A&(m>0)]=cv2.GC_PR_FGD
    gc[cv2.erode(m,np.ones((31,31),np.uint8))>0]=cv2.GC_FGD
    gc[A&(cv2.dilate(m,np.ones((61,61),np.uint8))==0)]=cv2.GC_BGD
    sub=np.ascontiguousarray(gc[y0:y1,x0:x1]); img=np.ascontiguousarray(L[y0:y1,x0:x1,:3])
    bm=np.zeros((1,65),np.float64); fm=np.zeros((1,65),np.float64)
    cv2.grabCut(img,sub,None,bm,fm,6,cv2.GC_INIT_WITH_MASK)
    g=np.zeros(A.shape,np.uint8); g[y0:y1,x0:x1]=((sub==cv2.GC_FGD)|(sub==cv2.GC_PR_FGD)).astype(np.uint8)
    g=cv2.morphologyEx(g,cv2.MORPH_OPEN,np.ones((7,7),np.uint8)); g=cv2.morphologyEx(g,cv2.MORPH_CLOSE,np.ones((15,15),np.uint8))
    n,lb,st,_=cv2.connectedComponentsWithStats(g)
    if n>1: g=(lb==1+int(np.argmax(st[1:,cv2.CC_STAT_AREA]))).astype(np.uint8)
    m0=cv2.erode(m,np.ones((5,5),np.uint8))
    m=W.fill_holes(g|m0)&A.astype(np.uint8)
    # the edit's untouched duvet (the reveal): pixels equal to the stack below within dE 5 are not the throw
    dEs=np.linalg.norm(W.lab(cv2.GaussianBlur(L[...,:3],(0,0),1.5))-W.lab(cv2.GaussianBlur(U,(0,0),1.5)),axis=2)
    same=cv2.morphologyEx((dEs<5).astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    m=m&(1-same)
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(41,41)))&A.astype(np.uint8)
    n,lb,st,_=cv2.connectedComponentsWithStats(m)
    if n>1: m=(lb==1+int(np.argmax(st[1:,cv2.CC_STAT_AREA]))).astype(np.uint8)
    m=W.fill_holes(m)&A.astype(np.uint8)
    return m, dict(fg_lab=np.round(mf,1).tolist(), bg_lab=np.round(mb,1).tolist())
if __name__=='__main__':
    fr,s,out=sys.argv[1:4]; x0,y0,x1,y1=map(int,sys.argv[4].split(','))
    c=W.load_cfg(f'{SCR}/fb128/{fr}/cfg.json')
    m,info=throw_mask(c,s); print(info, m.sum())
    L=cv2.imread(os.path.join(W.sdir(c,s),'qa1','layer.png'),-1)
    A=(L[...,3]>127)
    im=W.all_defaults(c).astype(np.float32)
    ov=im.copy(); ov[A&(m==0)]=ov[A&(m==0)]*0.4+np.array([0,0,255])*0.6; ov[m>0]=ov[m>0]*0.6+np.array([0,255,0])*0.4
    cv2.imwrite(out,np.hstack([im,ov])[y0:y1].astype(np.uint8)[:, list(range(x0,x1))+list(range(2720+x0,2720+x1))])
