"""Step 4: the new planar shadows of MB1 carried to MB0, $0. (a) the old MB0 shadows on the wall are removed with the empty-room plate, matched in tone;
(b) the shadow of MB1 = new frame / shadow-free frame, per pixel, filled smoothly where a product hides the plane in MB1;
(c) each plane patch is warped by its own homography (geo2.plane_H) and multiplied on MB0; (d) the MB0 products get their own pixels back.
Plane patches, metres (from the two views: vase bases triangulate to the ledge lip at y 17.84, z 1.103; the table top to z 0.55):"""
from sp import *
PATCH=[('wall behind the shelf vases','y',17.66,[(-1.3,1.106),(0.45,1.106),(0.45,1.85),(-1.3,1.85)]),
       ('ledge front under the shelf vases','y',17.84,[(-1.3,0.97),(0.45,0.97),(0.45,1.103),(-1.3,1.103)]),
       ('wall behind the right table','y',17.66,[(0.1,0.56),(1.05,0.56),(1.05,1.15),(0.1,1.15)]),
       ('right table top','z',0.546,[(0.18,17.68),(0.78,17.68),(0.78,18.12),(0.18,18.12)])]
OLD0=dict(shelfL=[1200,490,1445,702],shelfR=[1650,505,1885,702],right_wall=[1925,825,2235,972])
c1=geo2.Cam.load('MB1','mediterranean');c0=geo2.Cam.load('MB0','mediterranean')
a=cv2.imread(O+'mb0--v3.png').astype(np.float32);e=cv2.imread(C71+'med0/e0.png').astype(np.float32);M0=np.load(C71+'paint-med/mb0-masks.npz')
prod=np.zeros(a.shape[:2],np.uint8)
for k in M0.files:
  if k not in('bed','throw','curtains','pillowcases','cushions'): prod|=(M0[k]>127).astype(np.uint8)*255
pd=cv2.dilate(prod,np.ones((5,5),np.uint8))
# (a)
z=np.zeros(a.shape[:2],np.uint8)
for q in OLD0.values(): z[q[1]:q[3],q[0]:q[2]]=255
ok=((z==0)&(pd==0)).astype(np.float32);sg=45;ratio=np.clip(cv2.GaussianBlur(a*ok[...,None],(0,0),sg)/np.maximum(cv2.GaussianBlur(e*ok[...,None],(0,0),sg),1e-3),.7,1.3)
al=np.minimum(cv2.GaussianBlur(z,(0,0),5).astype(np.float32)/255,1)[...,None];c=a*(1-al)+e*ratio*al;cv2.imwrite(S+'mb0-clean.png',c.clip(0,255).astype(np.uint8))
# (b)
n1=cv2.imread(S+'mb1-new.png').astype(np.float32);r1=cv2.imread(S+'clean.png').astype(np.float32);M1=dict(np.load(S+'mb1-masks.npz'));p1=np.zeros(n1.shape[:2],np.uint8)
for k in M1: p1|=M1[k]
p1=cv2.dilate(p1,np.ones((17,17),np.uint8));R1=cv2.GaussianBlur((n1+2)/(r1+2),(0,0),1.5);R1=np.clip(R1,.4,1.5)
for y in np.nonzero(p1.any(1))[0]:       # behind a product MB1 does not see the plane: each row is carried in from the two sides of the product, nothing is drawn
  xs=np.nonzero(p1[y])[0];runs=np.split(xs,np.nonzero(np.diff(xs)>1)[0]+1)
  for r in runs:
    x0,x1=max(r[0]-1,0),min(r[-1]+1,R1.shape[1]-1);t=np.clip(((r-x0)/(x1-x0)-.7)/.3,0,1)[:,None];   # the hidden strip is on the window side of the product: it keeps the window-side value and meets the far side only in its last third
    R1[y,r]=R1[y,x0]*(1-t)+R1[y,x1]*t
R1=np.where(p1[...,None]>0,cv2.GaussianBlur(R1,(0,0),2.5),R1)   # behind a product: carried in from around it
# (c)
tot=np.ones_like(a);rep={}
for name,ax,val,poly in PATCH:
  H=geo2.plane_H(c1,c0,ax,val);W,m=geo2.warp(R1,H);W=np.clip(W.astype(np.float32),.4,1.5)
  pts=[(x,val,zz) if ax=='y' else (x,zz,val) for x,zz in poly];pm=np.zeros(a.shape[:2],np.uint8);cv2.fillPoly(pm,[np.int32(np.round(c0.px(np.array(pts,float))))],255)
  pm=cv2.GaussianBlur(cv2.erode(pm,np.ones((9,9),np.uint8)),(0,0),4).astype(np.float32)[...,None]/255*(m[...,None]>0);tot=tot*(1-pm)+W*pm*tot
  rep[name]=dict(plane=f'{ax}={val}',darkest=round(float(W[pm[...,0]>.5].min()),3) if (pm>.5).any() else None,mean=round(float(W[pm[...,0]>.5].mean()),3))

out=c*tot
# (d)
pe=cv2.dilate(prod,np.ones((3,3),np.uint8))   # the MB0 masks are 1 px tight
s=cv2.GaussianBlur(pe,(0,0),.7).astype(np.float32)[...,None]/255;out=out*(1-s)+a*s;o8=out.clip(0,255).astype(np.uint8);o8[pe>127]=a.astype(np.uint8)[pe>127]
cv2.imwrite(S+'mb0-planar.png',o8);print(json.dumps(rep,indent=1));json.dump(dict(patches=rep,old_shadow_zones=OLD0),open(S+'mb0-transfer.json','w'),indent=1)
for n,q in dict(shelf=[1150,430,1850,720],right=[1850,780,2250,1030]).items(): cv2.imwrite(f'{S}x2-mb0-{n}.jpg',cv2.resize(np.vstack([a[q[1]:q[3],q[0]:q[2]].astype(np.uint8),o8[q[1]:q[3],q[0]:q[2]]]),None,fx=1.7,fy=1.7,interpolation=cv2.INTER_CUBIC),[1,90])
