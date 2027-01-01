"""Round 2 of mb0.py: the same carry-over of the planar shadows MB1 -> MB0, from the round-2 MB1 (r2-mb1-b.png), with: the MB0 masks corrected (dark base rows cut,
right edge of the left shelf vase 2 px in: its light rim was inside the mask); the old contact shadows on the MB0 table top inpainted before the new ones are carried by the table plane;
the carried shading of the right table limited to +-3% of colour shift (the pink bounce of MB1 looked like a stain in MB0). Writes r2-mb0-planar.png."""
from sp import *
PATCH=[('wall behind the shelf vases','y',17.66,[(-1.3,1.106),(0.45,1.106),(0.45,1.85),(-1.3,1.85)]),
       ('ledge front under the shelf vases','y',17.84,[(-1.3,0.97),(0.45,0.97),(0.45,1.103),(-1.3,1.103)]),
       ('wall behind the right table','y',17.66,[(0.1,0.56),(1.05,0.56),(1.05,1.15),(0.1,1.15)]),
       ('right table top','z',0.546,[(0.18,17.68),(0.78,17.68),(0.78,18.12),(0.18,18.12)])]
OLD0=dict(shelfL=[1200,490,1445,702],shelfR=[1650,505,1885,702],right_wall=[1925,825,2235,972])
c1=geo2.Cam.load('MB1','mediterranean');c0=geo2.Cam.load('MB0','mediterranean')
a=cv2.imread(O+'mb0--v3.png').astype(np.float32);e=cv2.imread(C71+'med0/e0.png').astype(np.float32);M0=np.load(C71+'paint-med/mb0-masks.npz')
M0={k:(M0[k]>127).astype(np.uint8)*255 for k in M0.files if k not in('bed','throw','curtains','pillowcases','cushions')}
for k,y in dict(shelf_vase_left=674,shelf_vase_right=675,bedside_carafe=982,candle_holders=997).items(): M0[k][y:]=0
M0['shelf_vase_left']&=np.roll(M0['shelf_vase_left'],-2,axis=1)
np.savez_compressed(S+'mb0-masks-r2.npz',**M0);prod=np.zeros(a.shape[:2],np.uint8)
for k in M0: prod|=M0[k]
# old contact shadows on the table top: what is clearly darker than the wood round it, inpainted (the plate has another table, it cannot be used here)
g=cv2.cvtColor(a.astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32);tt=np.zeros(a.shape[:2],np.uint8);tt[966:1014,1930:2185]=255;tt[cv2.dilate(prod,np.ones((5,5),np.uint8))>0]=0
ref=cv2.medianBlur(cv2.inpaint(a.astype(np.uint8),cv2.dilate(prod,np.ones((5,5),np.uint8)),3,cv2.INPAINT_TELEA),41);refg=cv2.cvtColor(ref,cv2.COLOR_BGR2GRAY).astype(np.float32)
blob=((g<refg*.86)&(tt>0)).astype(np.uint8)*255;blob=cv2.dilate(cv2.morphologyEx(blob,cv2.MORPH_OPEN,np.ones((3,3),np.uint8)),np.ones((7,7),np.uint8));blob[tt==0]=0
a_in=cv2.inpaint(a.astype(np.uint8),blob|((cv2.dilate(prod,np.ones((5,5),np.uint8))>0)&(cv2.dilate(blob,np.ones((9,9),np.uint8))>0)).astype(np.uint8)*255,5,cv2.INPAINT_TELEA).astype(np.float32);print('table blobs px',int((blob>0).sum()))
pd=cv2.dilate(prod,np.ones((5,5),np.uint8))
# (a)
z=np.zeros(a.shape[:2],np.uint8)
for q in OLD0.values(): z[q[1]:q[3],q[0]:q[2]]=255
ok=((z==0)&(pd==0)).astype(np.float32);sg=45;ratio=np.clip(cv2.GaussianBlur(a*ok[...,None],(0,0),sg)/np.maximum(cv2.GaussianBlur(e*ok[...,None],(0,0),sg),1e-3),.7,1.3)
al=np.minimum(cv2.GaussianBlur(z,(0,0),5).astype(np.float32)/255,1)[...,None];fill=e*ratio
# right wall: the fill takes the colour (a*, b* at low frequency) of the frame's own plaster beside the zone, so no pink or warm cast of the plate or of the lamp comes in
q=OLD0['right_wall'];Lf=cv2.cvtColor((fill/255).clip(0,1).astype(np.float32),cv2.COLOR_BGR2LAB);La=cv2.cvtColor((a/255).astype(np.float32),cv2.COLOR_BGR2LAB);ring=(cv2.dilate(z,np.ones((61,61),np.uint8))>0)&(z==0)&(pd==0);ring[:q[1]-40]=0;ring[q[3]:]=0;ring[:,:q[0]-60]=0;ring[:,q[2]+60:]=0
inz=np.zeros(z.shape,bool);inz[q[1]:q[3],q[0]:q[2]]=True;lo=cv2.GaussianBlur(Lf,(0,0),12)
for ch in(1,2): Lf[...,ch]=np.where(inz,Lf[...,ch]-lo[...,ch]+np.median(La[...,ch][ring]),Lf[...,ch])
fill=np.where(inz[...,None],cv2.cvtColor(Lf,cv2.COLOR_LAB2BGR)*255,fill);print('right wall colour a*,b* of the frame beside the zone',np.median(La[...,1][ring]).round(1),np.median(La[...,2][ring]).round(1))
c=a_in*(1-al)+fill*al
# (b)
n1=cv2.imread(S+'r2-mb1-b.png').astype(np.float32);r1=cv2.imread(S+'clean.png').astype(np.float32);M1=dict(np.load(S+'mb1-masks.npz'));p1=np.zeros(n1.shape[:2],np.uint8)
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
  if 'right table' in name: Y=W.mean(2,keepdims=True);W=Y*np.clip(W/Y,.97,1.03)
  pts=[(x,val,zz) if ax=='y' else (x,zz,val) for x,zz in poly];pm=np.zeros(a.shape[:2],np.uint8);cv2.fillPoly(pm,[np.int32(np.round(c0.px(np.array(pts,float))))],255)
  pm=cv2.GaussianBlur(cv2.erode(pm,np.ones((9,9),np.uint8)),(0,0),4).astype(np.float32)[...,None]/255*(m[...,None]>0);tot=tot*(1-pm)+W*pm*tot
  rep[name]=dict(plane=f'{ax}={val}',darkest=round(float(W[pm[...,0]>.5].min()),3) if (pm>.5).any() else None,mean=round(float(W[pm[...,0]>.5].mean()),3))

out=c*tot
# (d)
pe=prod.copy()
s=cv2.GaussianBlur(pe,(0,0),.7).astype(np.float32)[...,None]/255;out=out*(1-s)+a*s;o8=out.clip(0,255).astype(np.uint8);o8[pe>127]=a.astype(np.uint8)[pe>127]
cv2.imwrite(S+'r2-mb0-planar.png',o8);print(json.dumps(rep,indent=1));json.dump(dict(patches=rep,old_shadow_zones=OLD0),open(S+'r2-mb0-transfer.json','w'),indent=1)
for n,q in dict(shelf=[1150,430,1850,720],right=[1850,780,2250,1030]).items(): cv2.imwrite(f'{S}x2-r2-mb0-{n}.jpg',cv2.resize(np.vstack([a[q[1]:q[3],q[0]:q[2]].astype(np.uint8),o8[q[1]:q[3],q[0]:q[2]]]),None,fx=1.7,fy=1.7,interpolation=cv2.INTER_CUBIC),[1,90])
