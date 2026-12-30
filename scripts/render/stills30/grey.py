"""grey.py id [flip=1] [hex=] [Lg=] [vs=] [fill=] [src=]: a still shot on neutral grey -> the studio field. The backdrop is modelled and divided out (shadow = ratio);
the product is taken by a matte cut against the grey, its edge pixels taken from just inside it (no grey rim), then set on the field."""
import sys; sys.path.insert(0,'/tmp/claude-0/s/413234451779/scratchpad/stills')
from flat import *
def gmask(l,F,use,wt=4.5):
    r=l/F; lum=np.clip(r@np.array([.2126,.7152,.0722]),1e-4,None); lr=np.log(np.clip(r,1e-4,None)); ll=np.log(lum)
    off=cv2.GaussianBlur(np.abs(lr-ll[...,None]).max(2).astype(np.float32),(0,0),1)
    la=lab(to_srgb(r*to_lin(np.array([.545,.541,.533])))); warm=cv2.GaussianBlur(la[...,2],(0,0),1.5)
    dark=(lum<.97)&(warm<wt); fg=(((lum>1.10)|(warm>wt+1.5))&~dark).astype(np.uint8); fg=cv2.morphologyEx(fg,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); fg=cv2.morphologyEx(fg,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))
    n,lb,st,_=cv2.connectedComponentsWithStats(fg); fg=np.isin(lb,[z for z in range(1,n) if st[z,4]>.03*st[1:,4].max()]).astype(np.uint8)
    g=np.full(fg.shape,cv2.GC_PR_BGD,np.uint8); g[fg>0]=cv2.GC_PR_FGD; g[cv2.erode(dark.astype(np.uint8),np.ones((9,9),np.uint8))>0]=cv2.GC_BGD; g[cv2.erode(fg,np.ones((13,13),np.uint8))>0]=cv2.GC_FGD; g[cv2.dilate(fg,np.ones((41,41),np.uint8))==0]=cv2.GC_BGD
    im=np.clip(to_srgb(l)*255,0,255).astype(np.uint8); im=np.ascontiguousarray(im)
    cv2.grabCut(im,g,None,np.zeros((1,65)),np.zeros((1,65)),6,cv2.GC_INIT_WITH_MASK); q=((g==1)|(g==3)).astype(np.uint8)
    q=cv2.morphologyEx(q,cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); n,lb,st,_=cv2.connectedComponentsWithStats(q); q=np.isin(lb,[z for z in range(1,n) if st[z,4]>.03*st[1:,4].max()]).astype(np.uint8)
    inv=(1-q).astype(np.uint8); n,lb,st,_=cv2.connectedComponentsWithStats(inv)
    for z in range(1,n):
        if st[z,4]<.0008*q.size: q[lb==z]=1
    return q>0
def shadow(m,wall=False,st=1.):
    """the cast shadow drawn in code from the product's own outline: light from the upper left, soft, darkest at the contact, gone within ~15% of the frame"""
    H,W=m.shape; ys,xs=np.nonzero(m); y0,y1,x0,x1=ys.min(),ys.max(),xs.min(),xs.max(); h=y1-y0; w=x1-x0; M=m.astype(np.float32); out=np.zeros((H,W),np.float32); T=lambda A:cv2.warpAffine(M,np.float32(A),(W,H),flags=cv2.INTER_AREA)
    if wall:
        for f,s,a in((.02,.010,.16),(.045,.022,.13),(.07,.035,.07)): out=1-(1-out)*(1-a*cv2.GaussianBlur(T([[1,0,f*W],[0,1,f*W*.9]]),(0,0),s*W))
        return 1-np.clip(out*st,0,.6)
    # the foot: the lowest outline of every column that is near the ground
    bot=np.where(m.any(0),H-1-np.argmax(m[::-1],0),-1); foot=np.zeros((H,W),np.float32); r=max(3,int(.02*w))
    for x in range(x0,x1+1):
        g=y1-bot[x]
        if bot[x]>=0 and g<.30*h: foot[max(0,bot[x]-r):min(H,bot[x]+3),x]=1
    for f,s,a in((.004,.004,.42),(.012,.010,.24),(.03,.020,.16)): out=1-(1-out)*(1-a*cv2.GaussianBlur(cv2.warpAffine(foot,np.float32([[1,0,f*W],[0,1,f*W*.35]]),(W,H)),(0,0),s*W))
    # the thrown shadow: the outline laid on the floor, to the right, in slices of growing height, softness and lightness
    for lo,hi,s,a in((0,.16,.010,.17),(0,.34,.018,.11),(0,.55,.030,.07)):
        sl=np.zeros((H,W),np.float32); c0=int(y1-hi*h); sl[max(0,c0):y1+1]=M[max(0,c0):y1+1]; k=.62; q=.16       # height -> right by k, up the floor by q
        out=1-(1-out)*(1-a*cv2.GaussianBlur(cv2.warpAffine(sl,np.float32([[1,-k,k*y1],[0,q,y1*(1-q)]]),(W,H),flags=cv2.INTER_AREA),(0,0),s*W))
    return 1-np.clip(out*st,0,.6)
def run_grey(i,src=None,flip=False,hex=None,Lg=.6,ab=1.,vs=1.,hs=1.,fill=.72,deg=2,gain=None,wall=False,sh=1.,wt=4.5,add=None,cl=0):
    im=cv2.imread(src or (S+f'raw/{i}-t2.png' if os.path.exists(S+f'raw/{i}-t2.png') else S+f'raw/{i}.png'))[...,::-1]/255.
    if flip: im=im[:,::-1]
    l=to_lin(im); R,u=ratio(im,deg); F=ratio.F; m=segm(src or (S+f'raw/{i}-t2.png' if os.path.exists(S+f'raw/{i}-t2.png') else S+f'raw/{i}.png'),flip)
    if add is not None: pg=np.zeros(m.shape,np.uint8); cv2.fillPoly(pg,[np.array(add).reshape(-1,2).astype(np.int32)],1); m|=pg>0
    if cl: m=cv2.morphologyEx(np.pad(m.astype(np.uint8),60),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(cl),int(cl))))[60:-60,60:-60]>0
    # product exposure: the grey field was meant as #8B8A88 -> scale so that it is; the cast of the backdrop is taken out
    g0=to_lin(np.array([0x8B,0x8A,0x88])/255.); P=l/F*g0/FIELD*(gain or 1.)
    if hex: P=recol(P,m,hex.lstrip('#'),Lg,ab)
    inn=cv2.erode(m.astype(np.uint8),np.ones((5,5),np.uint8)); _,lab_=cv2.distanceTransformWithLabels((1-inn).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
    iy,ix=np.nonzero(inn); idx=np.zeros(lab_.max()+1,np.int64); idx[lab_[iy,ix]]=np.arange(len(iy)); near=idx[lab_]; Pe=P[iy[near],ix[near]]; P=np.where((inn>0)[...,None],P,Pe)
    Sh=shadow(m,wall,sh)[...,None]**np.array([.90,1.0,1.13])      # a shadow on the cream field is a little warm, as on the other stills
    al=cv2.GaussianBlur(m.astype(np.float32),(0,0),.9)[...,None]; X=al*P+(1-al)*Sh
    if vs!=1. or hs!=1.: z=(int(X.shape[1]*hs),int(X.shape[0]*vs)); X=cv2.resize(X.astype(np.float32),z,interpolation=cv2.INTER_AREA).astype(float); m=cv2.resize(m.astype(np.uint8),z,interpolation=cv2.INTER_NEAREST)>0
    o,mo,k=frame(X,m,fill); o=tidy(quiet(o,mo),mo); np.save(S+f'out/{i}.npy',o.astype(np.float16)); save(o,S+f'out/{i}.png'); cv2.imwrite(S+f'out/{i}-mask.png',mo.astype(np.uint8)*255); return check(i,o,mo,k)
if __name__=='__main__':
    kw={}; ids=[]
    for a in sys.argv[1:]:
        if '=' in a: k,v=a.split('=',1); kw[k]=v if k in('hex','src') else (v=='1' if k in('flip','wall') else (int(v) if k=="deg" else float(v)))
        else: ids.append(a)
    for i in ids: run_grey(i,**kw)
