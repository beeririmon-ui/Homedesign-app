"""Round 3: complete product masks for MB1. The round-1 masks (grabCut) missed parts (the rim of the small jar, handles), and what a mask misses came from the take:
that is how the jar got another rim (audit N-2). Here a product pixel is one that differs from the background WITHOUT the product (empty-room plate, tone matched to mb1--v2)
in colour, or is brighter than it, or far darker than any shadow; an old shadow (darker, same colour) does not count. Then the component that touches the round-1 mask, holes filled
unless they show background (handle loops). Writes mb1-masks-r3.npz and an overlay to check by eye."""
from sp import *
a=cv2.imread(O+'mb1--v2.png');e=cv2.imread(C71+'empty/MB1.png').astype(np.float32);M=dict(np.load(S+'mb1-masks.npz'));af=a.astype(np.float32)
prod=np.zeros(a.shape[:2],np.uint8)
for k in M: prod|=M[k]
ok=(cv2.dilate(prod,np.ones((41,41),np.uint8))==0).astype(np.float32);sg=45;tone=np.clip(cv2.GaussianBlur(af*ok[...,None],(0,0),sg)/np.maximum(cv2.GaussianBlur(e*ok[...,None],(0,0),sg),1e-3),.7,1.3);bg=(e*tone).clip(0,255)
La=cv2.cvtColor(af/255,cv2.COLOR_BGR2LAB);Lb=cv2.cvtColor(bg/255,cv2.COLOR_BGR2LAB);dc=np.hypot(La[...,1]-Lb[...,1],La[...,2]-Lb[...,2]);dl=La[...,0]-Lb[...,0]
T=dict(pitcher=(6.5,99,-45),jar=(6.5,99,-45),shelfL=(5,8,-45),shelfR=(3.2,5,-60),nvase=(3.5,6,-60))
N=dict(M)
for k,(tc,tb,td) in T.items():
  m=M[k];ys,xs=np.nonzero(m);x0,x1,y0,y1=xs.min()-14,xs.max()+15,ys.min()-14,ys.max()+3;c=((dc>tc)|(dl>tb)|(dl<td)).astype(np.uint8);c[:y0]=0;c[y1:]=0;c[:,:x0]=0;c[:,x1:]=0
  for o in M:
    if o!=k: c[cv2.dilate(M[o],np.ones((3,3),np.uint8))>0]=0
  c=cv2.morphologyEx(c,cv2.MORPH_OPEN,np.ones((2,2),np.uint8));n,lab=cv2.connectedComponents(c|((m>0).astype(np.uint8)));keep=np.isin(lab,np.unique(lab[m>0]))&(lab>0)
  f=keep.astype(np.uint8);cn,_=cv2.findContours(f,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);g=np.zeros_like(f);cv2.drawContours(g,cn,-1,1,-1);hole=(g>0)&(f==0)&(dc<tc*.7)&(np.abs(dl)<25);g[cv2.morphologyEx(hole.astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3),np.uint8))>0]=0
  N[k]=g*255;print(k,int((m>0).sum()),'->',int(g.sum()))
np.savez_compressed(S+'mb1-masks-r3.npz',**N)
for n,q in dict(shelf=[1220,460,1700,650],right=[1770,760,1970,930],left=[880,710,1040,860]).items():
  c=a[q[1]:q[3],q[0]:q[2]].copy();c=cv2.resize(c,None,fx=4,fy=4,interpolation=cv2.INTER_NEAREST)
  for k,F in N.items():
    cn,_=cv2.findContours(cv2.resize(F[q[1]:q[3],q[0]:q[2]],None,fx=4,fy=4,interpolation=cv2.INTER_NEAREST),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE);cv2.drawContours(c,cn,-1,(0,0,255),1)
  cv2.imwrite(S+f'm3-{n}.jpg',c,[1,88])
