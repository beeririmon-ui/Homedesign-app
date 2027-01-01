"""Round 2, the sill vase in MB1 = the MB0 take, so the two views agree. The shutter of the two paintings is NOT one plane that a homography can carry: against the vase it is
5.4 vases tall in MB1 and 3.5 in MB0. So the shading is carried relative to the vase: the MB0 shading (frame with the take / frame before it) is scaled by the size ratio of
the vase in the two views (1/1.74, measured on the masks) about the vase base, and multiplied on the MB1 shutter without its old shadow (clean.png).
The sill itself (rows from 752) is a 15 px sliver in MB1 and keeps the shading of mb1--v3. Behind the MB0 vase the shading is continued from its right side."""
from sp import *
b=cv2.imread(S+'r2-mb1-b.png').astype(np.float32);cl=cv2.imread(S+'clean.png').astype(np.float32);v2=cv2.imread(O+'mb1--v2.png')
n0=cv2.imread(S+'r2-mb0-new.png').astype(np.float32);p0=cv2.imread(S+'r2-mb0-planar.png').astype(np.float32);M0=np.load(S+'mb0-masks-r2.npz')['sill_vase'];M1=np.load(S+'mb1-masks.npz')['sill']
def base(m):
  ys,xs=np.nonzero(m);return xs[ys>=ys.max()-4].mean(),ys.max(),xs.max()-xs.min()+1,ys.max()-ys.min()+1
x0,y0,w0,h0=base(M0);x1,y1,w1,h1=base(M1);sc=(w1/w0+h1/h0)/2;print('vase MB0',w0,h0,'MB1',w1,h1,'scale',round(sc,3))
R0=np.clip(cv2.GaussianBlur((n0+2)/(p0+2),(0,0),1.5),.35,1.3);hid=cv2.dilate(M0,np.ones((9,9),np.uint8))
for y in np.nonzero(hid.any(1))[0]:
  xs=np.nonzero(hid[y])[0];R0[y,xs]=R0[y,min(xs.max()+1,R0.shape[1]-1)]
# the dark right edge of the MB0 shutter (x 334-352) is a 1 px misregistration away from rainbow values: the shading is carried across it; and the shading is brightness only (+-2% colour)
t=((np.arange(334,353)-333)/20)[None,:,None];R0[:,334:353]=R0[:,333:334]*(1-t)+R0[:,353:354]*t;Y=R0.mean(2,keepdims=True);R0=np.clip(Y*np.clip(R0/Y,.98,1.02),.35,1.04);R0=cv2.GaussianBlur(R0,(0,0),1.5)
A=np.float32([[sc,0,x1-sc*x0],[0,sc,y1-sc*y0]]);W=cv2.warpAffine(R0,A,(2720,1530),flags=cv2.INTER_AREA,borderValue=(1,1,1))
reg=np.zeros(b.shape[:2],np.uint8);reg[630:751,612:757]=255;al=cv2.GaussianBlur(reg,(0,0),3).astype(np.float32)[...,None]/255;al[:, 757:]=0;al[752:]=0
out=b*(1-al)+cl*W*al;m=cv2.erode(M1,np.ones((3,3),np.uint8));pm=cv2.GaussianBlur(m,(0,0),.7).astype(np.float32)[...,None]/255;out=out*(1-pm)+v2*pm;o8=out.clip(0,255).astype(np.uint8);o8[m>127]=v2[m>127];cv2.imwrite(S+'r2-mb1-new.png',o8)
q=[560,620,1110,880];cv2.imwrite(S+'x2-r2-mb1-sill.jpg',cv2.resize(np.vstack([cv2.imread(O+'mb1--v3.png')[q[1]:q[3],q[0]:q[2]],o8[q[1]:q[3],q[0]:q[2]]]),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC),[1,90])
