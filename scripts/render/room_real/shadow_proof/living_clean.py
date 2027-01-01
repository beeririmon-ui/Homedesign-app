"""FB174 round 2, boho living M0-B (audit L-1, L-2), step 1, $0: lamp masks, the old lamp shadows removed with the empty-room plate (tone matched
at low frequency, sigma 18, so the warm glow round each shade keeps its fall-off), and the numbers for the light sheet."""
from sp import *
OL=R+'assets/renders/room-real-boho-living-2027-01-01/';SL=C71+'paint-living/shadow/'
a=cv2.imread(OL+'m0-b--v2.png');e=cv2.imread(C71+'empty/M0-B.png').astype(np.float32);Lab=cv2.cvtColor(a.astype(np.float32)/255,cv2.COLOR_BGR2LAB)
BOX=dict(left=[1221,548,1310,661],right=[2038,498,2142,628]);M={}
for k,(x0,y0,x1,y1) in BOX.items():
  p=14;X0,Y0,X1,Y1=x0-p,y0-p,x1+p,y1+p;l=Lab[Y0:Y1,X0:X1];ring=np.ones(l.shape[:2],bool);ring[6:-6,6:-6]=0;w=np.median(l[ring],0)
  d=np.hypot(l[...,1]-w[1],l[...,2]-w[2]);m=np.full(l.shape[:2],cv2.GC_PR_BGD,np.uint8);m[ring]=cv2.GC_BGD;m[(d>9)|(l[...,0]<w[0]-38)]=cv2.GC_PR_FGD;m[(d>16)]=cv2.GC_FGD
  cv2.grabCut(a[Y0:Y1,X0:X1],m,None,np.zeros((1,65)),np.zeros((1,65)),5,cv2.GC_INIT_WITH_MASK);mm=((m==1)|(m==3)).astype(np.uint8)*255
  F=np.zeros(a.shape[:2],np.uint8);F[Y0:Y1,X0:X1]=mm;M[k]=F;print(k,int((mm>0).sum()))
np.savez_compressed(SL+'masks.npz',**M);prod=M['left']|M['right'];pd=cv2.dilate(prod,np.ones((5,5),np.uint8))
OLD=dict(left=[1288,540,1372,705],right=[2112,505,2250,668])
z=np.zeros(a.shape[:2],np.uint8)
for q in OLD.values(): z[q[1]:q[3],q[0]:q[2]]=255
z[pd>0]=0;ok=((cv2.dilate(z,np.ones((9,9),np.uint8))==0)&(pd==0)).astype(np.float32);af=a.astype(np.float32);sg=18
def nr(sg): return cv2.GaussianBlur(af*ok[...,None],(0,0),sg)/np.maximum(cv2.GaussianBlur(e*ok[...,None],(0,0),sg),1e-3),cv2.GaussianBlur(ok,(0,0),sg)[...,None]
(r1,w1),(r2,w2)=nr(sg),nr(60);t=np.clip(w1/.35,0,1);ratio=np.clip(r1*t+r2*(1-t),.75,1.3)   # inside a zone the tone comes from further away
al=np.minimum(cv2.GaussianBlur(z,(0,0),4).astype(np.float32)/255,1)[...,None];c=af*(1-al)+e*ratio*al;c=c.clip(0,255).astype(np.uint8);c[prod>0]=a[prod>0];cv2.imwrite(SL+'clean.png',c)
q=[1150,440,2300,740];v=np.vstack([a[q[1]:q[3],q[0]:q[2]],c[q[1]:q[3],q[0]:q[2]]]);cv2.imwrite(SL+'x-clean.jpg',v,[1,90])
cam=geo2.Cam.load('M0-B','boho');print({n:np.round(cam.on('y',0,uv),2).tolist() for n,uv in dict(patch_top_left=(1100,623),patch_right=(1300,836),sconceL=(1265,600),sconceR=(2090,560),frame1_tl=(1365,570)).items()})
