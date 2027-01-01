import sys;sys.path.insert(0,'/home/user/homedesign-app/scripts/render/room_real/collage')
import med
from go import *
a_,b_=med.C['MB0'],med.C['MB1'];pos=[1.55,17.98,0];F=cv2.imread(R+'assets/renders/room-real-med-master-2027-01-01/mb1--v2.png')
k=a_.ppm(pos)/b_.ppm([1.75,17.95,0]);u,v=a_.px(pos);print('tree scale',k,u,v)
x0,y0,x1,y1=2275,370,2720,1390;t=F[y0:y1,x0:x1];M=np.float32([[k,0,u-(2535-2275)*k],[0,k,v-(y1-y0)*k]])
n=cv2.imread(S+'n10.png').astype(np.float32);o8=cv2.imread(S+'n8.png').astype(np.float32)
# wall right of the table: without the half shadow of the table
z=np.zeros((1530,2720),np.uint8);cv2.fillPoly(z,[np.int32([(2224,1012),(2300,960),(2480,960),(2480,1180),(2224,1180)])],255);q=cv2.GaussianBlur(z,(0,0),9).astype(np.float32)[...,None]/255
tb=np.zeros_like(z);cv2.rectangle(tb,(2200,1000),(2216,1260),255,-1);q*=1-tb[...,None]/255.;n=n*(1-q)+o8*q
# olive tree: whole canopy of MB1 with the wall between its leaves
g=cv2.cvtColor(t,6).astype(np.float32);bk=cv2.GaussianBlur(g,(0,0),25);lf=((g<bk-10)&(g<135)).astype(np.uint8);lf[845:]=0;r=np.zeros_like(lf);cv2.fillPoly(r,[np.int32([(0,10),(445,10),(445,560),(330,600),(305,900),(200,900),(215,560),(0,520)])],1);lf&=r;lf[200:286,:70]=0
ca=cv2.morphologyEx(lf,cv2.MORPH_CLOSE,cv2.getStructuringElement(2,(25,25)));ca=cv2.dilate(ca,np.ones((5,5)));ca=cv2.GaussianBlur((ca*255).astype(np.uint8),(0,0),2.5)
W=cv2.warpAffine(t,M,(2720,1530),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE).astype(np.float32);A=cv2.warpAffine(ca,M,(2720,1530)).astype(np.float32)[...,None]/255;A[1150:]=0
Z=np.load(S+'mb0-masks.npz');A*=1-cv2.GaussianBlur(cv2.dilate(Z['magazine_holder'],np.ones((5,5))),(0,0),1).astype(np.float32)[...,None]/255
# same wall tone: low tone of the room under the canopy
lw=lambda i,m:cv2.GaussianBlur(i*m,(0,0),30)/(cv2.GaussianBlur(m,(0,0),30)+1e-3)
ow=(1-cv2.dilate(Z['fixed_tree'],np.ones((9,9)))/255.).astype(np.float32)[...,None].repeat(3,2);lm=cv2.warpAffine(1-cv2.dilate(lf,np.ones((5,5))),M,(2720,1530),borderValue=0).astype(np.float32)[...,None].repeat(3,2)
W*=np.clip(lw(n,ow)/np.maximum(lw(W,lm),1),.8,1.25);n=n*(1-A)+W*A;cv2.imwrite(S+'n11in.png',n.clip(0,255).astype(np.uint8));cv2.imwrite(S+'v.png',crop(S+'n11in.png',[1870,480,2720,1530]))
t="""Edit image 1, a detail of a photograph of a bedroom corner: clay tiles, a white plaster wall with one plaster ledge, a small olive tree in a clay pot at the right edge, a black floor lamp, and in front of the pot a black iron magazine holder with a cane sling and two blank cream magazines. Some parts were cut out and pasted in. Return the same picture as one real photograph. The magazine holder keeps EXACTLY its place, outline, size and shape, two round arches, the rear one clearly taller, one sling of natural open cane; all its feet stand on the tiles with a narrow dark contact, and one soft low shadow lies on the tiles at its right side and behind it. The olive tree keeps its place, size and leaves, seen clean against the plaster, no pale rim; the straight white ledge runs on behind it to the right edge; its soft low shadow falls on the wall to the right. Its clay pot is whole and round behind the holder. The lamp: thin straight black pole, whole round flat black foot on the tiles, partly behind the bed. The wall is one continuous, softly uneven grey-white plaster down to one clean straight foot line, no stripes, no patches, no seam beside the bedside table. The clay tiles have clean joints. The bed with its linen, towel and fringe, the table and the things on it stay exactly as they are, same camera, same framing. Light: late June afternoon, white sun from the window far at the left, low shade here, soft shadows to the right. No cut edge, nothing floating, nothing added, no text."""
if len(sys.argv)>1: call0('corner',[crop(S+'n11in.png',[1870,660,2720,1530] if 0 else [1870,680,2720,1530])],t,2,ar='1:1',note='retake: leaves, table seam, shadow of the holder')
