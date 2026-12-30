"""Helpers of the round. Canvas 2720x1530. atlas(): sheet of our own studio stills. reg(): model output -> canvas by affine registration on the reference frame (architecture only, whole frame, never per product)."""
import cv2,numpy as np,sys
S='/tmp/claude-0/s/413234451779/scratchpad/rwb2/';R='/home/user/homedesign-app/'
rd=lambda p:cv2.resize(cv2.imread(p),(2720,1530),interpolation=cv2.INTER_CUBIC)
def cell(p,t,n=420):
    i=cv2.imread(R+p,-1)
    if i.shape[2]==4: a=i[...,3:]/255.;i=(i[...,:3]*a+235*(1-a)).astype(np.uint8)
    s=n/max(i.shape[:2]);i=cv2.resize(i,None,fx=s,fy=s,interpolation=3);c=np.full((n+44,n+10,3),235,np.uint8);c[:i.shape[0],:i.shape[1]]=i;cv2.putText(c,t,(6,n+32),0,.8,(30,30,30),2);return c
def atlas(out,items,cols=5):
    o=[cell(p,t) for p,t in items]
    while len(o)%cols:o.append(np.full_like(o[0],235))
    cv2.imwrite(out,np.vstack([np.hstack(o[i:i+cols]) for i in range(0,len(o),cols)]))
def reg(img,ref,out):
    e=rd(img);b=rd(ref);g=lambda i:cv2.GaussianBlur(cv2.cvtColor(cv2.resize(i,(1360,765),interpolation=3),6),(0,0),1.5)
    W=np.eye(2,3,dtype=np.float32);cc,W=cv2.findTransformECC(g(b),g(e),W,cv2.MOTION_AFFINE,(3,200,1e-6),None,5);W[:,2]*=2
    print('cc %.4f'%cc,W.round(4).tolist());cv2.imwrite(out,cv2.warpAffine(e,W,(2720,1530),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REFLECT_101))
if __name__=='__main__': reg(*sys.argv[1:4])
