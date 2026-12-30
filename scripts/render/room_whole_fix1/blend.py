"""blend.py <base> <edit> <out> x0,y0,x1,y1 feather "px,py px,py ..." : lay a model edit of a crop back over the finished room.
The whole crop is registered to the base (affine, unchanged pixels only), the tone drift of the model is removed with a smooth field
measured on the ring outside the mask, and the region goes in with a wide soft seam. --obj "poly": only this area counts as redrawn, the tone field is measured everywhere else. --keep "poly": the product keeps the colour the model gave it (no tone field inside). The product itself is never moved or resized."""
import sys,cv2,numpy as np
def arg(k): return [tuple(map(int,p.split(','))) for p in sys.argv[sys.argv.index(k)+1].split()] if k in sys.argv else None
TH=40
def load(p): return cv2.imread(p).astype(np.float32)
def fit(base,edit,box,poly,feather,tone=True,reg=True,keep=None,obj=None):
    x0,y0,x1,y1=box;c=base[y0:y1,x0:x1];h,w=c.shape[:2];e=cv2.resize(edit,(w,h),interpolation=cv2.INTER_AREA if edit.shape[1]>w else 2)
    m=np.zeros((h,w),np.uint8);cv2.fillPoly(m,[np.int32([(px-x0,py-y0) for px,py in poly])],255)
    out=(cv2.dilate(m,np.ones((15,15)))==0).astype(np.uint8)*255
    g=lambda i:cv2.GaussianBlur(cv2.cvtColor(i.clip(0,255).astype(np.uint8),6),(0,0),1.2)
    W=np.eye(2,3,dtype=np.float32)
    try:
        assert reg
        cc,W=cv2.findTransformECC(g(c),g(e),W,cv2.MOTION_AFFINE,(3,120,1e-6),out,5)
        print('ecc %.4f'%cc,'drift px %.2f %.2f'%(W[0,2],W[1,2]),'scale %.4f %.4f'%(W[0,0],W[1,1]))
        e=cv2.warpAffine(e,W,(w,h),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
    except (cv2.error,AssertionError) as x: print('no registration',str(x)[:80])
    if tone:
        if obj:
            o=np.zeros((h,w),np.uint8);cv2.fillPoly(o,[np.int32([(px-x0,py-y0) for px,py in obj])],255);out=255-o
        d=c-e;ok=((np.abs(d).max(2)<TH)&(out>0)).astype(np.float32);num=0;den=0
        for s in(12,40,120): k=cv2.GaussianBlur(ok,(0,0),s);n=cv2.GaussianBlur(d*ok[...,None],(0,0),s);num=num+n/s**2;den=den+k/s**2
        f=num/np.maximum(den,1e-6)[...,None];print('tone field mean',f[m>0].mean(0).round(1),'residual out',np.abs((d-f)[out>0]).mean().round(2));K=np.ones((h,w),np.float32)
        if keep: K0=np.zeros((h,w),np.uint8);cv2.fillPoly(K0,[np.int32([(px-x0,py-y0) for px,py in keep])],255);K=1-cv2.GaussianBlur(K0,(0,0),5).astype(np.float32)/255
        e=e+f*K[...,None]
    a=cv2.GaussianBlur(m,(0,0),feather/2.2).astype(np.float32)/255
    inside=np.zeros((h,w),np.float32);b=2;inside[b if y0>0 else 0:h-(b if y1<base.shape[0] else 0), b if x0>0 else 0:w-(b if x1<base.shape[1] else 0)]=1
    a*=inside
    return e,a
if __name__=='__main__':
    B,E,O,bx,fe,po=sys.argv[1:7];box=list(map(int,bx.split(',')));poly=[tuple(map(int,p.split(','))) for p in po.split()]
    base=load(B);e,a=fit(base,load(E),box,poly,float(fe),tone='--notone' not in sys.argv,reg='--noreg' not in sys.argv,obj=arg('--obj'),keep=arg('--keep'));x0,y0,x1,y1=box
    base[y0:y1,x0:x1]=base[y0:y1,x0:x1]*(1-a[...,None])+e*a[...,None];cv2.imwrite(O,base.clip(0,255).round().astype(np.uint8))
