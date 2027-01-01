"""Step 4b: the one MB0 zone that was painted (sill vase, in the sun) goes back into mb0-planar; the MB0 products then get their own pixels back."""
from sp import *
import back
back.NEAR['sill0']=dict(sill_vase=110)
M0=np.load(C71+'paint-med/mb0-masks.npz');a=cv2.imread(O+'mb0--v3.png');b=cv2.imread(S+'mb0-planar.png').astype(np.float32)
back.back(b,'sill0',S+'sill0-1.png',dict(sill_vase=(M0['sill_vase']>127).astype(np.uint8)*255))
# under the base the take's vase is 1-2 px taller than ours (ECC keeps 0.8% of vertical scale): in a 6 px band under the base the pixels stay those of mb0-planar
m=(M0['sill_vase']>127).astype(np.uint8);ys,xs=np.nonzero(m);bd=(cv2.dilate(m,np.ones((13,13),np.uint8))>0)&(m==0);bd[:ys.max()-14]=0
w=cv2.GaussianBlur(bd.astype(np.float32),(0,0),1.5)[...,None];b=b*(1-w)+cv2.imread(S+'mb0-planar.png').astype(np.float32)*w
prod=np.zeros(a.shape[:2],np.uint8)
for k in M0.files:
  if k not in('bed','throw','curtains','pillowcases','cushions'): prod|=(M0[k]>127).astype(np.uint8)*255
s=cv2.GaussianBlur(prod,(0,0),.7).astype(np.float32)[...,None]/255;b=b*(1-s)+a*s;o=b.clip(0,255).astype(np.uint8);o[prod>127]=a[prod>127];cv2.imwrite(S+'mb0-new.png',o)
print('product pixels changed:',int((np.abs(o.astype(int)-a).max(2)[prod>127]>0).sum()));q=[0,640,560,1000]
cv2.imwrite(S+'x2-mb0-sill.jpg',cv2.resize(np.vstack([a[q[1]:q[3],q[0]:q[2]],o[q[1]:q[3],q[0]:q[2]]]),None,fx=1.6,fy=1.6,interpolation=cv2.INTER_CUBIC),[1,90])
