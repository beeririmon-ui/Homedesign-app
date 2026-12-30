"""room_whole/rw.py: shared tools of the whole-room method.
fit    register a model edit to the base inside a box (affine on unchanged pixels) and take out the model's tone drift
lay    lay boxes of an edit over the base with a wide soft seam (empties, fixes)
cut    from a picture WITH an item and the same picture WITHOUT it: object RGBA + relight pair (dark = multiply, light = colour-dodge)
over   out = min(1, below * dark / (1 - light)), then the object over it
Nothing is moved, resized or painted: every pixel is the model's."""
import cv2,numpy as np
W,H=2720,1530
def load(p):
    im=cv2.imread(p) if isinstance(p,str) else p
    if im.shape[1]!=W: im=cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA if im.shape[1]>W else cv2.INTER_CUBIC)
    return im.astype(np.float32)
def window(h,w,x0,y0,x1,y1,f):
    """1 inside, smooth fall to 0 at the box border; no fall where the box meets the picture border"""
    def ax(n,a,b,N):
        t=np.ones(n,np.float32);r=.5-.5*np.cos(np.pi*(np.arange(f)+.5)/f)
        if a>0:t[:f]=np.minimum(t[:f],r)
        if b<N:t[-f:]=np.minimum(t[-f:],r[::-1])
        return t
    return ax(h,y0,y1,H)[:,None]*ax(w,x0,x1,W)[None]
def fit(base,edit,box,ex=None,m=90,tone=True,thr=30,verbose=''):
    """edit (whole canvas) registered to base around box. ex: bool canvas mask of pixels that really changed (kept out of the maths)"""
    x0,y0,x1,y1=box;X0,Y0,X1,Y1=max(0,x0-m),max(0,y0-m),min(W,x1+m),min(H,y1+m)
    b=base[Y0:Y1,X0:X1];e=edit[Y0:Y1,X0:X1];h,w=b.shape[:2]
    g=lambda i:cv2.GaussianBlur(cv2.cvtColor(i.clip(0,255).astype(np.uint8),6),(0,0),1.5).astype(np.float32)
    d=cv2.GaussianBlur(np.abs(b-e).max(2),(0,0),3)
    chg=d>thr if ex is None else ex[Y0:Y1,X0:X1]
    M=np.eye(2,3,dtype=np.float32);cc=0
    for k in range(2):
        ok=(cv2.dilate(chg.astype(np.uint8),np.ones((13,13)))==0).astype(np.uint8)*255
        try:
            cc,M=cv2.findTransformECC(g(b),g(e),M,cv2.MOTION_AFFINE,(3,80,1e-6),ok,5)
            if max(abs(M[0,0]-1),abs(M[1,1]-1),abs(M[0,1]),abs(M[1,0]))>.02 or np.abs(M[:,2]).max()>25: raise cv2.error('wild')
        except cv2.error: M=np.eye(2,3,dtype=np.float32);break
        r=cv2.warpAffine(edit[Y0:Y1,X0:X1],M,(w,h),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
        if ex is None: chg=cv2.GaussianBlur(np.abs(b-r).max(2),(0,0),3)>thr*.8
    e=cv2.warpAffine(edit[Y0:Y1,X0:X1],M,(w,h),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
    f=0
    if tone:
        ok=(cv2.dilate(chg.astype(np.uint8),np.ones((9,9)))==0).astype(np.float32);D=b-e;num=0;den=0
        for s in(25,70,200): k=cv2.GaussianBlur(ok,(0,0),s);n=cv2.GaussianBlur(D*ok[...,None],(0,0),s);num=num+n/s**2;den=den+k/s**2
        f=num/np.maximum(den,1e-6)[...,None];f=np.where(den[...,None]>1e-7,f,0)
    e=e+f;sl=(slice(y0-Y0,y1-Y0),slice(x0-X0,x1-X0))
    if verbose: print(f'{verbose}: ecc {cc:.3f} shift {M[0,2]:.1f},{M[1,2]:.1f} tone {np.round(np.mean(f,axis=(0,1)),1) if tone else 0}')
    return e[sl]
def lay(base,edit,boxes,f=45,ex=None,verbose=True):
    o=base.copy()
    for n,b in boxes.items():
        e=fit(base,edit,b,ex,verbose=n if verbose else '');x0,y0,x1,y1=b;a=window(y1-y0,x1-x0,*b,f)[...,None];o[y0:y1,x0:x1]=o[y0:y1,x0:x1]*(1-a)+e*a
    return o

_S=None
def isnet(rgb,path=None):
    """general object segmenter (IS-Net, onnx). returns 0..1 map"""
    global _S
    import os
    if _S is None:   # Apache-2.0 isnet-general-use.onnx (rembg release v0.0.0); $ISNET, $ORTLIB = a pip --target folder with onnxruntime
        import sys;sys.path.append(os.environ.get('ORTLIB',''));import onnxruntime as ort;_S=ort.InferenceSession(path or os.environ['ISNET'],providers=['CPUExecutionProvider'])
    h,w=rgb.shape[:2];x=cv2.resize(rgb.clip(0,255).astype(np.uint8)[...,::-1],(1024,1024),interpolation=cv2.INTER_LINEAR).astype(np.float32)/255-.5
    p=_S.run(None,{_S.get_inputs()[0].name:x.transpose(2,0,1)[None]})[0].squeeze();p=(p-p.min())/(p.max()-p.min()+1e-6)
    return cv2.resize(p,(w,h),interpolation=cv2.INTER_LINEAR)

def seed_mask(c,b,seed,how='isnet',prior=None,band=9,thr=16,it=4,choke=0.,thin=False,smooth=0,shrink=0):
    """alpha of the item in crop c. seed: box in crop coordinates. how: isnet = compact things; diff = isnet gated by the difference to the empty picture (open racks);
    grab = GrabCut round a prior mask (textiles that keep the pose of an already cut option)"""
    h,w=c.shape[:2];x0,y0,x1,y1=seed;box=np.zeros((h,w),np.float32);box[max(0,y0):y1,max(0,x0):x1]=1
    if how in('isnet','diff'):
        m=int(.22*max(x1-x0,y1-y0))+12;X0,Y0,X1,Y1=max(0,x0-m),max(0,y0-m),min(w,x1+m),min(h,y1+m)
        p=np.zeros((h,w),np.float32);p[Y0:Y1,X0:X1]=isnet(c[Y0:Y1,X0:X1]);p*=box
        if how=='diff':
            d=np.abs(c-b).max(2);d=cv2.GaussianBlur(d,(0,0),.8);k=cv2.morphologyEx((d>thr).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3)));p=p*cv2.GaussianBlur(k.astype(np.float32),(0,0),.7)
        a=np.clip((p-.35-choke)/.3,0,1);a=a*a*(3-2*a)
    else:
        P=prior.astype(np.uint8);K=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*band+1,)*2);g=np.full((h,w),cv2.GC_BGD,np.uint8);g[cv2.dilate(P,K)>0]=cv2.GC_PR_BGD;g[P>0]=cv2.GC_PR_FGD;g[cv2.erode(P,K)>0]=cv2.GC_FGD
        cv2.grabCut(c.clip(0,255).astype(np.uint8),g,None,np.zeros((1,65)),np.zeros((1,65)),it,cv2.GC_INIT_WITH_MASK);k=((g==1)|(g==3)).astype(np.uint8);k=cv2.morphologyEx(k,cv2.MORPH_OPEN,np.ones((3,3)))
        if smooth: k=cv2.medianBlur(k*255,smooth)//255
        if shrink: k=cv2.erode(k,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*shrink+1,)*2))
        a=cv2.GaussianBlur(k.astype(np.float32),(0,0),.9);a=np.clip((a-.3)/.6,0,1)
        if thin:   # cords and wires of the prior that GrabCut or the opening would lose
            t=P-cv2.morphologyEx(P,cv2.MORPH_OPEN,np.ones((7,7)));t=((t>0)&(np.abs(c-b).max(2)>14)).astype(np.float32);a=np.maximum(a,np.clip(cv2.GaussianBlur(t,(0,0),.7)*1.6,0,1))
    n,l,s,_=cv2.connectedComponentsWithStats((a>.5).astype(np.uint8))
    if n>1:
        keep=[i for i in range(1,n) if s[i,4]>max(12,.004*s[1:,4].max())];q=cv2.dilate(np.isin(l,keep).astype(np.uint8),np.ones((5,5)));a=a*q
    return a
def spill(c,a):
    """edge pixels take the colour of the item just inside, so no background colour travels with the cut-out"""
    k=(a>.93).astype(np.float32);n=0;d=0
    for s in(1.2,2.5,5): g=cv2.GaussianBlur(k,(0,0),s);n=n+cv2.GaussianBlur(c*k[...,None],(0,0),s)/s**4;d=d+g/s**4
    f=n/np.maximum(d,1e-6)[...,None];t=np.clip((a-.6)/.35,0,1)[...,None];return np.where(d[...,None]>1e-6,c*t+f*(1-t),c)
def relight(c,b,a,fade,box,lighten=True,darken=True,dead=.018,near=2.,far=9.,skip=None,gain=1.,sat=1.,top=None,tint=0.,reach=0):
    """ratio picture c/b around the item: fine close to it, smooth further away, wide fall to 1 at the box border. skip: bool map of things that are not light (neighbours that changed)"""
    h,w=a.shape;o=cv2.dilate((a>.03).astype(np.uint8),np.ones((5,5)))>0
    if skip is not None: o=o|skip
    k=1-o.astype(np.float32);lr={}
    for s in(near,far):
        gb=lambda i:cv2.GaussianBlur(i,(0,0),s);d=gb(k)[...,None];C=gb((c+3)*k[...,None]);B=gb((b+3)*k[...,None])
        r=np.log(np.maximum(C,1e-4)/np.maximum(B,1e-4));lr[s]=(np.where(d>.02,r,0),d[...,0])
    # under the item: spread the values of its border inwards
    n=0;d=0   # nearest border first, so the contact line stays dark right up to the edge
    for q,ss in((near,(2,5)),(far,(14,40))):
        base=lr[q][0]*(lr[q][1]>.02)[...,None];kk=(lr[q][1]>.3).astype(np.float32)*k
        for s in ss: n=n+cv2.GaussianBlur(base*kk[...,None],(0,0),s)/s**4;d=d+cv2.GaussianBlur(kk,(0,0),s)/s**4
    fill=n/np.maximum(d,1e-9)[...,None]
    dist=cv2.distanceTransform((a<.5).astype(np.uint8),cv2.DIST_L2,5);t=np.clip((dist-4)/26,0,1)[...,None]
    r=lr[near][0]*(1-t)+lr[far][0]*t;m=cv2.GaussianBlur(k,(0,0),1.)[...,None];r=np.where(o[...,None],fill,r)*1.;r=r*m+fill*(1-m)
    mag=np.abs(r).max(2,keepdims=True);r=r*np.clip((mag-dead)/(2*dead),0,1)*gain
    r=r*window(h,w,*box,fade)[...,None]
    if sat<1:   # over strongly coloured neighbours the weak channels are noise: keep the brightness ratio, part of the hue shift
        g=r@np.float32([.114,.587,.299]);r=g[...,None]*(1-sat)+r*sat
    if tint: g=r@np.float32([.114,.587,.299]);r=r+g[...,None]*np.float32([tint,0,-tint])   # shade of this room is warm: blue falls a little more than red
    if reach: t=np.clip(dist/reach,0,1)[...,None];r=r*(.5+.5*np.cos(np.pi*t))   # shade dies out by this distance from the item
    if top: r=np.minimum(r,np.log(top))
    if not lighten:r=np.minimum(r,0)
    if not darken:r=np.maximum(r,0)
    return np.exp(r)
def pair(r):
    """ratio -> two 8-bit pictures the browser can use: dark (mix-blend-mode multiply) and light (color-dodge). dithered, so no banding"""
    n=np.random.default_rng(1).random(r.shape[:2])[...,None]-.5;D=np.minimum(r,1)*255;L=(1-1/np.maximum(r,1))*255
    return np.where(D>=254.7,255,D+n).clip(0,255).round().astype(np.uint8),np.where(L<=.3,0,L+n).clip(0,255).round().astype(np.uint8)
def over(im,x,y,obj=None,dark=None,light=None):
    h,w=(obj if obj is not None else dark).shape[:2];s=im[y:y+h,x:x+w]
    if dark is not None:s=s*(dark.astype(np.float32)/255)
    if light is not None:s=np.minimum(s/(1-light.astype(np.float32)/255*.9999),255)
    if obj is not None:q=obj.astype(np.float32);al=q[...,3:]/255;s=s*(1-al)+q[...,:3]*al
    im[y:y+h,x:x+w]=s;return im
