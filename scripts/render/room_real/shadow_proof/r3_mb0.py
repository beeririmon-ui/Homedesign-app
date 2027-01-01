"""Round 3, MB0 from mb0--v3 again (audit N-1, N-3). What was wrong in rounds 1-2: the wall round the products was REPLACED by the empty-room plate and the products pasted back by
tight masks, so every mask error showed (white halo, jagged edge, cut base corner), and the table top was inpainted (smear, torn plates).
Now nothing is replaced. The old shadow is divided out of the frame's own pixels: old = frame / (plate x tone), smoothed, carried across the products from outside them;
new = the MB1 shading carried by its plane (as before); frame x new / old, applied with a soft edge OUTSIDE the product masks. Product pixels and their own antialiased contour
stay those of mb0--v3; the table top of mb0--v3 is not touched at all (its own soft contact is kept; nothing is carried onto it, that would darken it twice).
Then the sill take sill0-r2-2 goes in, and the handle loop of its shutter shadow is closed in code (see loop()). Writes r3-mb0-new.png and r3-sill-shade.npy (for MB1)."""
from sp import *
import back
c1=geo2.Cam.load('MB1','mediterranean');c0=geo2.Cam.load('MB0','mediterranean')
a=cv2.imread(O+'mb0--v3.png').astype(np.float32);e=cv2.imread(C71+'med0/e0.png').astype(np.float32);Z=np.load(C71+'paint-med/mb0-masks.npz')
M0={k:(Z[k]>127).astype(np.uint8)*255 for k in Z.files if k not in('bed','throw','curtains','pillowcases','cushions')};prod=np.zeros(a.shape[:2],np.uint8)
for k in M0: prod|=M0[k]
bgm=prod.copy()                                    # for measuring the old shadow the dark base rows count as background, so the black arcs under the bases are divided out too
for k,y in dict(shelf_vase_left=674,shelf_vase_right=675).items(): bgm[y:][M0[k][y:]>0]=0
ZONE0=dict(shelfL=[1195,485,1450,705],shelfR=[1645,500,1890,705],right_wall=[1915,820,2240,972])
z=np.zeros(a.shape[:2],np.uint8)
for q in ZONE0.values(): z[q[1]:q[3],q[0]:q[2]]=255
ok=((z==0)&(cv2.dilate(prod,np.ones((5,5),np.uint8))==0)).astype(np.float32)
def nr(sg): return cv2.GaussianBlur(a*ok[...,None],(0,0),sg)/np.maximum(cv2.GaussianBlur(e*ok[...,None],(0,0),sg),1e-3),cv2.GaussianBlur(ok,(0,0),sg)[...,None]
(r1,w1),(r2,w2)=nr(45),nr(110);t=np.clip(w1/.3,0,1);tone=np.clip(r1*t+r2*(1-t),.7,1.3)
old=cv2.GaussianBlur((a+2)/(e*tone+2),(0,0),1.2);Y=old.mean(2,keepdims=True);old=Y*np.clip(old/Y,.97,1.03)        # brightness, +-3% colour
hole=cv2.dilate(bgm,np.ones((9,9),np.uint8));old=cv2.inpaint((old*170).clip(0,255).astype(np.uint8),hole,7,cv2.INPAINT_TELEA).astype(np.float32)/170
old=np.clip(np.where(hole[...,None]>0,cv2.GaussianBlur(old,(0,0),2),old),.35,1.0)
# new shading from MB1 (round-3 frame over the shadow-free frame), plane by plane
n1=cv2.imread(S+'r3-mb1-a.png').astype(np.float32);cl=cv2.imread(S+'clean.png').astype(np.float32);M1=dict(np.load(S+'mb1-masks-r3.npz'));p1=np.zeros(n1.shape[:2],np.uint8)
for k in M1: p1|=M1[k]
p1=cv2.dilate(p1,np.ones((17,17),np.uint8));R1=np.clip(cv2.GaussianBlur((n1+2)/(cl+2),(0,0),1.5),.4,1.5)
for y in np.nonzero(p1.any(1))[0]:
  xs=np.nonzero(p1[y])[0]
  for r in np.split(xs,np.nonzero(np.diff(xs)>1)[0]+1):
    x0,x1=max(r[0]-1,0),min(r[-1]+1,R1.shape[1]-1);tt=np.clip(((r-x0)/(x1-x0)-.7)/.3,0,1)[:,None];R1[y,r]=R1[y,x0]*(1-tt)+R1[y,x1]*tt
R1=np.where(p1[...,None]>0,cv2.GaussianBlur(R1,(0,0),2.5),R1)
PATCH=[('wall behind the shelf vases','y',17.66,[(-1.3,1.106),(0.45,1.106),(0.45,1.85),(-1.3,1.85)]),('ledge front under the shelf vases','y',17.84,[(-1.3,0.97),(0.45,0.97),(0.45,1.103),(-1.3,1.103)]),('wall behind the right table','y',17.66,[(0.1,0.56),(1.05,0.56),(1.05,1.15),(0.1,1.15)])]
new=np.ones_like(a)
for name,ax,val,poly in PATCH:
  W,m=geo2.warp(R1,geo2.plane_H(c1,c0,ax,val));W=np.clip(W.astype(np.float32),.4,1.5)
  if 'right table' in name: Yw=W.mean(2,keepdims=True);W=Yw*np.clip(W/Yw,.97,1.03)
  pm=np.zeros(a.shape[:2],np.uint8);cv2.fillPoly(pm,[np.int32(np.round(c0.px(np.array([(x,val,zz) for x,zz in poly],float))))],255)
  pm=cv2.GaussianBlur(cv2.erode(pm,np.ones((9,9),np.uint8)),(0,0),4).astype(np.float32)[...,None]/255*(m[...,None]>0);new=new*(1-pm)+W*pm*new
za=np.minimum(cv2.GaussianBlur(cv2.erode(z,np.ones((25,25),np.uint8)),(0,0),8).astype(np.float32)/255,1)[...,None]      # the zone fades out over ~25 px
fac=1+za*(new/old-1);pa=cv2.GaussianBlur(cv2.dilate(prod,np.ones((3,3),np.uint8)),(0,0),1.2).astype(np.float32)[...,None]/255;pa[prod>0]=1   # products: untouched, soft 1.2 px beyond them
# no bright patch where a shadow was taken out: at low frequency the corrected wall may not be brighter than the frame's own wall round the zone (carried in from a 50 px ring), times the new shading
ring=((cv2.dilate(z,np.ones((101,101),np.uint8))>0)&(z==0)&(cv2.dilate(prod,np.ones((9,9),np.uint8))==0)).astype(np.float32);gA=a.mean(2)
T=cv2.GaussianBlur(gA*ring,(0,0),45)/np.maximum(cv2.GaussianBlur(ring,(0,0),45),1e-3);wallm=(cv2.dilate(prod,np.ones((9,9),np.uint8))==0).astype(np.float32)
cur=cv2.GaussianBlur((a*fac).mean(2)*wallm,(0,0),14)/np.maximum(cv2.GaussianBlur(wallm,(0,0),14),1e-3);lim=np.clip(T*new.mean(2)/np.maximum(cur,1),.75,1.0);lim=cv2.GaussianBlur(lim,(0,0),6)[...,None]
fac=fac*(1+za*(lim-1))
# the 2 px round a product are a mix of product and wall: only their wall share is relit (additive), so the product's own edge is neither brightened nor replaced
dist=cv2.distanceTransform((prod==0).astype(np.uint8),cv2.DIST_L2,3);far=(dist>=3).astype(np.float32);Wold=cv2.GaussianBlur(a*far[...,None],(0,0),2.5)/np.maximum(cv2.GaussianBlur(far,(0,0),2.5),1e-3)[...,None]
share=np.clip(dist/2,0,1)[...,None];share[prod>0]=0
b=np.where(dist[...,None]>=2,a*fac,a+share*Wold*(fac-1));cv2.imwrite(S+'r3-mb0-planar.png',b.clip(0,255).astype(np.uint8))
# sill vase: the take of round 2, then the loop closed
pre=b.copy();back.NEAR['sill0']=dict(sill_vase=110);back.back(b,'sill0',S+'sill0-r2-2.png',dict(sill_vase=M0['sill_vase']))
mv=M0['sill_vase'];ys,xs=np.nonzero(mv);bd=(cv2.dilate(mv,np.ones((13,13),np.uint8))>0)&(mv==0);bd[:ys.max()-14]=0;w=cv2.GaussianBlur(bd.astype(np.float32),(0,0),1.5)[...,None];b=b*(1-w)+pre*w
def loop(Rs):
  """the shutter shadow of the take shows the handle as a ring with a light hole. Brightness only; a closing of the dark (min then max, 27 px) fills every light hole and notch
  smaller than a handle, then a blur along the boards (sigma 9 x 3 px) makes the edge a smear. Only above the sill line and right of the vase axis; nothing is added outside the take's shadow."""
  Yr=np.clip(Rs.mean(2),.3,1.05);k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(27,27));C=cv2.dilate(cv2.erode(Yr,k),k);C=np.minimum(cv2.GaussianBlur(C,(0,0),sigmaX=9,sigmaY=3),1.02)
  reg=np.zeros(Yr.shape,np.float32);reg[700:893,230:520]=1;reg=cv2.GaussianBlur(reg,(0,0),4);return (Yr*(1-reg)+C*reg)[...,None]*np.ones(3,np.float32)
Rs=loop((b+2)/(pre+2));near=cv2.GaussianBlur(cv2.dilate(mv,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(261,261))),(0,0),10).astype(np.float32)[...,None]/255
sh=np.zeros(a.shape[:2],np.float32);sh[640:893,200:560]=1;sh=cv2.GaussianBlur(sh,(0,0),3)[...,None];b=b*(1-sh)+pre*Rs*sh;np.save(S+'r3-sill-shade.npy',Rs[560:960,100:620].astype(np.float16))
pa2=cv2.GaussianBlur(prod,(0,0),.7).astype(np.float32)[...,None]/255;b=b*(1-pa2)+a*pa2;o=b.clip(0,255).astype(np.uint8);o[prod>0]=a.astype(np.uint8)[prod>0];cv2.imwrite(S+'r3-mb0-new.png',o)
print('product pixels changed vs v3:',{k:int((np.abs(o.astype(int)-a.astype(int)).max(2)[M0[k]>0]>0).sum()) for k in M0})
for n,q,f in(('shelf',[1150,440,1850,720],1.7),('right',[1880,800,2240,1030],3),('sill',[40,680,600,1010],2)): cv2.imwrite(f'{S}x-r3-mb0-{n}.jpg',cv2.resize(np.vstack([a[q[1]:q[3],q[0]:q[2]].astype(np.uint8),o[q[1]:q[3],q[0]:q[2]]]),None,fx=f,fy=f,interpolation=cv2.INTER_CUBIC),[1,90])
