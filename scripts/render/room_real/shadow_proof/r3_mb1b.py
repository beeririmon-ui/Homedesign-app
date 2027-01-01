"""Round 3, MB1 second step: the shutter shading of the sill vase = the MB0 shading with the loop closed (r3-sill-shade.npy), carried relative to the vase as in r2_shutter.py
(scale = size ratio of the vase in the two views, about its base). Rows from 752 (the sill strip) keep mb1--v4. Writes r3-mb1-b.png."""
from sp import *
b=cv2.imread(S+'r3-mb1-a.png').astype(np.float32);cl=cv2.imread(S+'clean.png').astype(np.float32);v2=cv2.imread(O+'mb1--v2.png')
Z=np.load(C71+'paint-med/mb0-masks.npz');M0=(Z['sill_vase']>127).astype(np.uint8)*255;M1=np.load(S+'mb1-masks.npz')['sill'];R0=np.ones((1530,2720,3),np.float32);R0[560:960,100:620]=np.load(S+'r3-sill-shade.npy').astype(np.float32)
def base(m):
  ys,xs=np.nonzero(m);return xs[ys>=ys.max()-4].mean(),ys.max(),xs.max()-xs.min()+1,ys.max()-ys.min()+1
x0,y0,w0,h0=base(M0);x1,y1,w1,h1=base(M1);sc=(w1/w0+h1/h0)/2;hid=cv2.dilate(M0,np.ones((9,9),np.uint8))
for y in np.nonzero(hid.any(1))[0]:
  xs=np.nonzero(hid[y])[0];R0[y,xs]=R0[y,min(xs.max()+1,R0.shape[1]-1)]
W=cv2.warpAffine(np.clip(R0,.35,1.04),np.float32([[sc,0,x1-sc*x0],[0,sc,y1-sc*y0]]),(2720,1530),flags=cv2.INTER_AREA,borderValue=(1,1,1))
reg=np.zeros(b.shape[:2],np.uint8);reg[630:751,612:757]=255;al=cv2.GaussianBlur(reg,(0,0),3).astype(np.float32)[...,None]/255;al[:,757:]=0;al[752:]=0
out=b*(1-al)+cl*W*al;m=cv2.erode(M1,np.ones((3,3),np.uint8));pm=cv2.GaussianBlur(m,(0,0),.7).astype(np.float32)[...,None]/255;out=out*(1-pm)+v2*pm;o8=out.clip(0,255).astype(np.uint8);o8[m>127]=v2[m>127];cv2.imwrite(S+'r3-mb1-b.png',o8);print('scale',round(sc,3))
q=[580,620,800,800];cv2.imwrite(S+'x-r3-sill1.jpg',cv2.resize(np.hstack([cv2.imread(O+'mb1--v4.png')[q[1]:q[3],q[0]:q[2]],o8[q[1]:q[3],q[0]:q[2]]]),None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC),[1,90])
q=[2100,1200,2440,1390];cv2.imwrite(S+'x-mag.jpg',cv2.resize(np.vstack([o8[q[1]:q[3],q[0]:q[2]],cv2.imread(C71+'empty/MB1.png')[q[1]:q[3],q[0]:q[2]]]),None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC),[1,90])
