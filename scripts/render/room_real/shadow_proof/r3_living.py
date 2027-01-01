"""Round 3, boho living (audit N-4): the faint peach patch right of the right wall lamp, where the silhouette was. It came with the empty-room plate (a ghost of an older lamp shadow).
Inside the patch box the plaster's colour (a*, b*) and brightness at low frequency (22 px) are set to those of the plaster above and below it;
grain and texture stay. Lamp pixels are not touched. Writes living r3.png."""
from sp import *
OL=R+'assets/renders/room-real-boho-living-2027-01-01/';SL=C71+'paint-living/shadow/';a=cv2.imread(OL+'m0-b--v3.png');M=dict(np.load(SL+'masks.npz'));prod=M['left']|M['right']
z=np.zeros(a.shape[:2],np.uint8);z[545:675,2185:2262]=255;ring=((cv2.dilate(z,np.ones((81,81),np.uint8))>0)&(z==0)).astype(np.float32);ring[:,:2180]=0;ring[:,2262:]=0   # above and below the box only: the woven wall plate begins at x 2267
L=cv2.cvtColor(a.astype(np.float32)/255,cv2.COLOR_BGR2LAB);nc=lambda x,w,sg:cv2.GaussianBlur(x*w,(0,0),sg)/np.maximum(cv2.GaussianBlur(w,(0,0),sg),1e-3);one=np.ones(a.shape[:2],np.float32);N=L.copy()
for ch in(0,1,2): N[...,ch]=L[...,ch]-cv2.GaussianBlur(L[...,ch],(0,0),22)+nc(L[...,ch],ring,40)
# towards the lamp (left edge of the box) the correction fades out over 50 px, so the lamp's own glow keeps its fall-off
al=cv2.GaussianBlur(z,(0,0),7).astype(np.float32)/255;ramp=np.clip((np.arange(a.shape[1])-2175)/30,0,1)[None,:];al=(al*ramp)[...,None]
o=(a*(1-al)+cv2.cvtColor(N,cv2.COLOR_LAB2BGR)*255*al).clip(0,255).astype(np.uint8);o[prod>0]=a[prod>0];cv2.imwrite(SL+'r3.png',o)
q=[1980,440,2330,720];cv2.imwrite(SL+'x-r3.jpg',cv2.resize(np.vstack([a[q[1]:q[3],q[0]:q[2]],o[q[1]:q[3],q[0]:q[2]]]),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC),[1,92])
