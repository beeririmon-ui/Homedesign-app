from m1h import *
import m0g
OUT=SRC
def mb1():
  back('k4.png',(330,960,1190,1444),'mb1-foot2-1.png','k5.png',[(350,985),(1100,1085),(1172,1190),(1165,1330),(1118,1366),(1040,1366),(900,1330),(835,1322),(800,1420),(350,1420)],f=8,)
  A=rd('k5.png').astype(np.float32)
  # sill vase: soften the stepped edge only
  vm=grab(rd('k5.png'),(445,625,575,800),[(490,680),(530,680),(535,740),(495,740)],'sv.png');ring=cv2.dilate(vm,np.ones((7,7)))&~cv2.erode(vm,np.ones((7,7)));ring[772:]=0
  k=cv2.GaussianBlur(ring,(0,0),1).astype(np.float32)[...,None]/255;A=A*(1-k)+cv2.GaussianBlur(A,(0,0),1.1)*k
  # soft shadow of the vase on the sill board, toward the room
  sh=np.zeros((H,W),np.uint8);cv2.ellipse(sh,(528,781),(42,8),0,0,360,255,-1);k=cv2.GaussianBlur(sh,(0,0),4).astype(np.float32)[...,None]/255*.45;v=cv2.GaussianBlur(vm,(0,0),1).astype(np.float32)[...,None]/255;A=A*(1-k*(1-v));return A
def mb0():
  back('u1.png',(1900,915,2720,1530),'mb0-corner-1.png','u2.png',[(2225,985),(2300,955),(2790,955),(2790,1600),(2452,1600),(2424,1500),(2385,1400),(2330,1335),(2275,1262),(2228,1200)],f=14)
  A=rd('u2.png').astype(np.float32);p=rd('p3.png').astype(np.float32)
  m=cv2.GaussianBlur(poly([(1950,935),(2182,935),(2182,1000),(2120,1004),(1950,1000)]),(0,0),5).astype(np.float32)[...,None]/255;g_=A[940:950,1960:2170].mean((0,1))/p[940:950,1960:2170].mean((0,1));A=A*(1-m)+p*g_*m
  # a thin dark step line at the bottom edge rows is mirrored by the registration; keep the generated rows
  return A
if __name__=='__main__':
  A=mb1();cv2.imwrite(S+'e1.png',A.clip(0,255).astype(np.uint8));B=mb0();cv2.imwrite(S+'e0.png',B.clip(0,255).astype(np.uint8))
  L=lambda i,p,r=14:cv2.cvtColor(i.clip(0,255).astype(np.uint8),cv2.COLOR_BGR2LAB)[int(p[1])-r:int(p[1])+r,int(p[0])-r:int(p[0])+r].reshape(-1,3).mean(0)*[100/255,1,1]-[0,128,128]
  for n,q in dict(wallR=(.55,Y,1.0),wallR2=(1.25,Y,1.6),wallTop=(.6,Y,2.0),wallL=(-1.8,Y,2.0),niche=(-.7,Y,2.05),nicheR=(0,Y,1.9),sunR=(-.3,Y,1.55)).items(): print(n,np.round(L(B,P('mb0',q)),1),np.round(L(A,P('mb1',q)),1))
