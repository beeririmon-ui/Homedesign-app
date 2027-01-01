"""Round 2, wall lamp, code only. (1) the orange halo on the plaster leaves: the low frequencies of the wall round the lamp go 80 % of the way to the empty-room plate
(tone matched), the plaster's own texture stays; a small soft glow stays under and beside the shade; (2) the shade is lit from within: gaps between the strands
brighter and warmer, strands toward the viewer darker, falling off from the bulb; (3) arm and plate shaded by the light sheet (window side lighter, far side and
underside darker) and taken down from studio brightness; (4) softened to the room's grain, light wrap. Writes relight/r2-lamp-a.png and relight/r2-nohalo.png (wall only)."""
from rl import *
a=cv2.imread(O+'mb1--v5.png');e=cv2.imread(C71+'empty/MB1.png').astype(np.float32);M=now_masks();m=M['lamp'];mu=m.astype(np.uint8);af=a.astype(np.float32);H,Wd=a.shape[:2]
X=np.arange(Wd,dtype=np.float32)[None,:].repeat(H,0);Y=np.arange(H,dtype=np.float32)[:,None].repeat(Wd,1);BULB=(1880.,505.)
def mblur(x,f,s): return cv2.GaussianBlur(x*(f[...,None] if x.ndim==3 else f),(0,0),s)/np.maximum(cv2.GaussianBlur(f,(0,0),s),1e-3)[...,None] if x.ndim==3 else cv2.GaussianBlur(x*f,(0,0),s)/np.maximum(cv2.GaussianBlur(f,(0,0),s),1e-3)
# 1 halo
free=(cv2.dilate(mu,np.ones((9,9),np.uint8))==0).astype(np.float32);far=((np.hypot(X-BULB[0],Y-BULB[1])>230)&(X<2000)).astype(np.float32)*free
tone=np.clip(mblur(af,far,80)/np.maximum(mblur(e,far,80),1e-3),.8,1.25);ref=e*tone                      # the plate in the tone of the frame far from the lamp
lo_a=mblur(af,free,14);lo_r=cv2.GaussianBlur(ref,(0,0),14);r=np.hypot(X-BULB[0],(Y-BULB[1]-10))
k=.8*np.clip(1-(r-150)/70,0,1)*np.clip((2010-X)/40,0,1)                                            # the zone of the halo; nothing right of the floor-lamp shade
keep=.55*np.exp(-(r/48)**2)                                                                          # the small glow that stays next to the shade
w=(k*(1-keep))[...,None];wall=af+w*(lo_r-lo_a);wall[m]=af[m];cv2.imwrite(W+'r2-nohalo.png',wall.clip(0,255).astype(np.uint8))
# 2-4 the lamp itself
ys,xs=np.nonzero(m);x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max();shade=m&(Y>468);arm=m&~shade
o=cv2.GaussianBlur(af,(0,0),.7);L=lab(o);l=L[...,0];hp=l-mblur(l,shade.astype(np.float32),5);rb=np.hypot(X-BULB[0],Y-BULB[1]);fall=np.exp(-(rb/38)**2)
gap=np.clip(hp/8,0,1);strand=np.clip(-hp/8,0,1)
L[...,0]=np.where(shade,l*(1+.22*fall*gap-.16*strand*(1-.5*fall))+6*fall*gap,l);L[...,2]=np.where(shade,L[...,2]+6*fall*gap,L[...,2]);L[...,1]=np.where(shade,L[...,1]+1.5*fall*gap,L[...,1])
u=np.clip((X-(x0+x1)/2)/((x1-x0)/2),-1,1);va=np.clip((Y-y0)/(468-y0),0,1)
L[...,0]=np.where(arm,L[...,0]*(.90-.12*u-.10*va**2),L[...,0]);L[...,2]=np.where(arm,L[...,2]*.9,L[...,2])
o=cv2.cvtColor(L,cv2.COLOR_LAB2BGR)*255
bg=cv2.GaussianBlur(cv2.inpaint(wall.clip(0,255).astype(np.uint8),cv2.dilate(mu,np.ones((7,7),np.uint8))*255,6,cv2.INPAINT_TELEA),(0,0),3).astype(np.float32)
A=np.clip((cv2.GaussianBlur(mu.astype(np.float32),(0,0),1.0)-.5)*2,0,1)[...,None];out=wall.copy();out[m]=(o*A+bg*(1-A))[m]
band=(cv2.dilate(mu,np.ones((5,5),np.uint8))>0)&~(cv2.erode(mu,np.ones((5,5),np.uint8))>0);out[band]=cv2.GaussianBlur(out,(0,0),.7)[band]
out=out.clip(0,255).astype(np.uint8);cv2.imwrite(W+'r2-lamp-a.png',out)
q=[1700,340,2060,600];cv2.imwrite(W+'t_lampa.jpg',np.hstack([cv2.resize(x[q[1]:q[3],q[0]:q[2]],None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC) for x in (a,out)]),[1,88])
