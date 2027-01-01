"""Round 3, magazine holder in MB1 (audit M1-7): it stands in open shade (the floor patch starts at y 1400), so the cane-net shadow on the tiles goes.
The empty-room plate has other tiles here, so it cannot be used. Step 1 ($0): the shadow polygon is filled with the one tile colour of the floor below it ( dividing the darkening out left the net pattern);
the black iron wires and the cane keep their pixels. Step 2: one take paints the tiles under the feet; only the
polygon is taken from it. usage: r3_mag.py clean | r3_mag.py back <take>"""
from sp import *
import back
POLY=np.int32([(2146,1290),(2176,1293),(2250,1303),(2335,1317),(2356,1306),(2384,1306),(2436,1336),(2430,1374),(2380,1386),(2250,1386),(2160,1370),(2138,1330)])
def wires(img):
  g=cv2.cvtColor(img.astype(np.uint8),cv2.COLOR_BGR2GRAY);L=cv2.cvtColor(img.astype(np.float32)/255,cv2.COLOR_BGR2LAB);w=((g<34)&(np.hypot(L[...,1],L[...,2])<14)).astype(np.uint8)*255
  box=np.zeros(g.shape,np.uint8);box[1020:1350,2140:2390]=255;cane=np.zeros(g.shape,np.uint8);cv2.fillPoly(cane,[np.int32([(2156,1225),(2345,1255),(2350,1318),(2300,1316),(2170,1290)])],255)
  return cv2.dilate((w&box)|cane,np.ones((3,3),np.uint8))
if sys.argv[1]=='clean':
  b=cv2.imread(S+'r3-mb1-b.png').astype(np.float32);hm=wires(b);z=np.zeros(b.shape[:2],np.uint8);cv2.fillPoly(z,[POLY],255)
  ring=(cv2.dilate(z,np.ones((61,61),np.uint8))>0)&(z==0)&(hm==0);ring[:1340]=0;col=np.median(b[ring],0);al=cv2.GaussianBlur(z,(0,0),4).astype(np.float32)[...,None]/255;al[:1300]=(z[:1300,:,None]>0)
  o=b*(1-al)+col*al;o[hm>0]=b[hm>0];cv2.imwrite(S+'r3-mag-in.png',o.clip(0,255).astype(np.uint8));np.save(S+'r3-mag-wires.npy',hm)
  q=[2100,1200,2460,1400];cv2.imwrite(S+'x-mag.jpg',cv2.resize(np.vstack([b[q[1]:q[3],q[0]:q[2]],o[q[1]:q[3],q[0]:q[2]]]).clip(0,255).astype(np.uint8),None,fx=2.5,fy=2.5,interpolation=cv2.INTER_CUBIC),[1,90])
else:
  b=cv2.imread(S+'r3-mag-in.png').astype(np.float32);keep=cv2.imread(S+'r3-mb1-b.png');hm=np.load(S+'r3-mag-wires.npy');z=np.zeros(b.shape[:2],np.uint8);cv2.fillPoly(z,[POLY],255)
  back.NEAR['mag']=dict(z=1);n=b.copy();back.back(n,'mag',f'{S}mag-{sys.argv[2]}.png',dict(z=cv2.dilate(z,np.ones((31,31),np.uint8))));al=cv2.GaussianBlur(z,(0,0),6).astype(np.float32)[...,None]/255
  # the take's tiles came out greyer than the floor round them: inside the polygon their colour (a*, b*) and brightness at low frequency follow the floor round the polygon
  ring=((cv2.dilate(z,np.ones((71,71),np.uint8))>0)&(z==0)&(hm==0)).astype(np.float32);ring[:1296]=0;Lk=cv2.cvtColor(keep.astype(np.float32)/255,cv2.COLOR_BGR2LAB);Ln=cv2.cvtColor((n/255).clip(0,1).astype(np.float32),cv2.COLOR_BGR2LAB)
  nc=lambda x,w,sg:cv2.GaussianBlur(x*w,(0,0),sg)/np.maximum(cv2.GaussianBlur(w,(0,0),sg),1e-3);fl=(hm==0).astype(np.float32)
  for ch in(1,2): Ln[...,ch]=Ln[...,ch]-nc(Ln[...,ch],fl,15)+nc(Lk[...,ch],ring,30)
  Ln[...,0]=Ln[...,0]*np.clip(nc(Lk[...,0],ring,30)/np.maximum(nc(Ln[...,0],fl,30),1),.9,1.2);n=cv2.cvtColor(Ln,cv2.COLOR_LAB2BGR)*255
  o=(b*(1-al)+n*al).clip(0,255).astype(np.uint8);o[hm>0]=keep[hm>0];cv2.imwrite(S+'r3-mb1-c.png',o)
  q=[2100,1200,2460,1400];cv2.imwrite(S+'x-mag2.jpg',cv2.resize(np.vstack([keep[q[1]:q[3],q[0]:q[2]],o[q[1]:q[3],q[0]:q[2]]]),None,fx=2.5,fy=2.5,interpolation=cv2.INTER_CUBIC),[1,90])
