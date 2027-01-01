"""Round 3, MB1, base mb1--v4. (N-2) pitcher, small jar and left-table vase go back from mb1--v2 by the complete masks of r3_masks.py, soft 1 px edge: the jar gets its wide rim back
(the seller photo shows the flared rim of v2; the narrow rim of v4 was the take's). Writes r3-mb1-a.png."""
from sp import *
v4=cv2.imread(O+'mb1--v4.png').astype(np.float32);v2=cv2.imread(O+'mb1--v2.png').astype(np.float32);N=dict(np.load(S+'mb1-masks-r3.npz'));b=v4.copy();U=np.zeros(b.shape[:2],np.uint8)
for k in('pitcher','jar','nvase'):
  m=cv2.morphologyEx(N[k],cv2.MORPH_OPEN,np.ones((3,3),np.uint8));n,lab,st,_=cv2.connectedComponentsWithStats(m);m=cv2.erode((lab==1+st[1:,4].argmax()).astype(np.uint8)*255,np.ones((3,3),np.uint8));N[k]=m;U|=m   # 1 px in: the outermost pixel of v2 is half old wall
np.savez_compressed(S+'mb1-masks-r3.npz',**N);al=cv2.GaussianBlur(U,(0,0),.8).astype(np.float32)[...,None]/255;b=b*(1-al)+v2*al;b[U>127]=v2[U>127];cv2.imwrite(S+'r3-mb1-a.png',b.clip(0,255).astype(np.uint8))
o=b.clip(0,255).astype(np.uint8);cv2.imwrite(S+'x-r3a.jpg',np.hstack([cv2.resize(x[770:930,1780:1960],None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC) for x in(v4.astype(np.uint8),o)]+[cv2.resize(o[720:850,900:1000],(492,640),interpolation=cv2.INTER_CUBIC)]),[1,90])
