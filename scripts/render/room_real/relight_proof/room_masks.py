"""Whole room, MB1: masks of every hard product in mb1--v6d. Old ones from the shadow proof; the left wall lamp from the seller cut in its box (ECC);
the magazine holder and the floor lamp (a prop, no seller cut) as what differs from the empty-room plate inside their boxes."""
from rl import *
a=cv2.imread(W+'r2.png');e=cv2.imread(C71+'empty/MB1.png').astype(np.float32);F=dict(np.load(PM+'shadow/mb1-masks-final.npz'));N=dict(np.load(W+'masks-now.npz'))
M={k:(v>0) for k,v in N.items()};M['lampR']=M.pop('lamp')
for k in ('sill','nvase','tray','candles'): M[k]=F[k]>0
# left wall lamp
c=cv2.imread(C71+'cut/lamp.png',-1);ys,xs=np.nonzero(c[...,3]>128);c=c[ys.min():ys.max()+1,xs.min():xs.max()+1];b=[948,463,1039,577];p=12
r=cv2.copyMakeBorder(cv2.resize(c,(b[2]-b[0],b[3]-b[1]),interpolation=cv2.INTER_AREA),p,p,p,p,cv2.BORDER_CONSTANT,value=(0,0,0,0));crop=a[b[1]-p:b[3]+p,b[0]-p:b[2]+p]
g1=cv2.cvtColor(crop,cv2.COLOR_BGR2GRAY).astype(np.float32);g0=cv2.cvtColor(r[...,:3],cv2.COLOR_BGR2GRAY).astype(np.float32);wm=np.eye(2,3,dtype=np.float32)
cc,wm=cv2.findTransformECC(g1,g0,wm,cv2.MOTION_AFFINE,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,200,1e-5),(cv2.erode(r[...,3],np.ones((5,5),np.uint8))>128).astype(np.uint8)*255,5);print('lampL ecc',round(cc,3),wm.round(2).tolist())
m=np.zeros(a.shape[:2],bool);m[b[1]-p:b[3]+p,b[0]-p:b[2]+p]=cv2.warpAffine(r,wm,(r.shape[1],r.shape[0]),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)[...,3]>128;M['lampL']=m
# magazine holder and floor lamp against the plate
af=a.astype(np.float32);prod=np.zeros(a.shape[:2],np.uint8);prod[380:1420,1950:2480]=1;ok=(cv2.dilate(prod,np.ones((41,41),np.uint8))==0).astype(np.float32)
tone=np.clip(cv2.GaussianBlur(af*ok[...,None],(0,0),45)/np.maximum(cv2.GaussianBlur(e*ok[...,None],(0,0),45),1e-3),.7,1.3);d=np.sqrt(((lab((e*tone).clip(0,255))-lab(af))**2).sum(2))
def comp(box,thr,close):
  s=np.zeros(a.shape[:2],np.uint8);s[box[1]:box[3],box[0]:box[2]]=(d[box[1]:box[3],box[0]:box[2]]>thr);s=cv2.morphologyEx(s,cv2.MORPH_CLOSE,np.ones((close,close),np.uint8));s=cv2.morphologyEx(s,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
  n,lb,st,_=cv2.connectedComponentsWithStats(s);return np.isin(lb,[i for i in range(1,n) if st[i,4]>300])
M['mag']=comp([2130,1010,2400,1365],12,9);fl=comp([1960,400,2420,1310],14,5)&~cv2.dilate(M['mag'].astype(np.uint8),np.ones((5,5),np.uint8)).astype(bool);M['floorlamp']=fl
np.savez_compressed(W+'masks-mb1.npz',**{k:v.astype(np.uint8)*255 for k,v in M.items()})
for k,v in M.items(): ys,xs=np.nonzero(v);print(k,xs.min(),ys.min(),xs.max()+1,ys.max()+1,int(v.sum()))
def ov(q,s,name):
  v=cv2.resize(a[q[1]:q[3],q[0]:q[2]],None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
  for k,mm in M.items():
    cn,_=cv2.findContours(cv2.resize(mm[q[1]:q[3],q[0]:q[2]].astype(np.uint8),None,fx=s,fy=s,interpolation=cv2.INTER_NEAREST),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE);cv2.drawContours(v,cn,-1,(0,0,255),1)
  cv2.imwrite(W+name,v,[1,85])
ov([580,430,1080,880],2,'t_m1.jpg');ov([1950,380,2450,1400],1,'t_m2.jpg')
