import sys,cv2,numpy as np;sys.path.insert(0,'/home/user/homedesign-app/scripts/render/room_whole_b1');import blend as B
from w3 import J
P=lambda s:[tuple(map(int,p.split(','))) for p in s.split()]
def okreg(base,edit,box,poly):
    x0,y0,x1,y1=box;c=base[y0:y1,x0:x1];h,w=c.shape[:2];e=cv2.resize(edit,(w,h),interpolation=3);m=np.zeros((h,w),np.uint8);cv2.fillPoly(m,[np.int32([(a-x0,b-y0) for a,b in poly])],255)
    o=(cv2.dilate(m,np.ones((15,15)))==0).astype(np.uint8)*255;g=lambda i:cv2.GaussianBlur(cv2.cvtColor(i.clip(0,255).astype(np.uint8),6),(0,0),1.2);W=np.eye(2,3,dtype=np.float32)
    try: _,W=cv2.findTransformECC(g(c),g(e),W,cv2.MOTION_AFFINE,(3,120,1e-6),o,5)
    except cv2.error: return False
    q=np.float32([[0,0,1],[w,0,1],[0,h,1],[w,h,1]]);d=np.abs(q@W.T-q[:,:2]).max();print('corner drift',round(float(d),1));return d<5
def put(base,edit,box,poly,fe=18,keep=None,obj=None,tone=True,reg=True):
    if reg:   # the model keeps the framing: a fit that moves a corner more than 5 px is a false match
        import io,contextlib
        f=io.StringIO()
        reg=okreg(base,B.load(edit) if isinstance(edit,str) else edit,box,P(poly))
    e,a=B.fit(base,B.load(edit) if isinstance(edit,str) else edit,box,P(poly),fe,keep=keep and P(keep),obj=obj and P(obj),tone=tone,reg=reg);x0,y0,x1,y1=box
    base[y0:y1,x0:x1]=base[y0:y1,x0:x1]*(1-a[...,None])+e*a[...,None];return base
def clean(base,plate,poly,pad=130,fe=30):
    p=np.array(P(poly));x0,y0=np.maximum(p.min(0)-pad,0);x1,y1=np.minimum(p.max(0)+pad,(2752,1536));pl=B.load(plate)
    return put(base,pl[y0:y1,x0:x1],(x0,y0,x1,y1),poly,fe,reg=False)
S=lambda n,b:cv2.imwrite(n,b.clip(0,255).round().astype(np.uint8))
