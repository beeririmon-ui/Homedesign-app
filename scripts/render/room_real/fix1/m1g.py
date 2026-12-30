from m1e import *
def join():
  back('h7.png',(0,0,2720,1530),'mb1-uni-1.png','k0.png',[(-90,-90),(2810,-90),(2810,1620),(-90,1620)])
  edges('k0.png');A=rd('k0.png').astype(np.float32);h=rd('h7.png').astype(np.float32)
  m=cv2.GaussianBlur(poly([(430,600),(590,600),(590,796),(430,796)]),(0,0),6).astype(np.float32)[...,None]/255;A=A*(1-m)+h*m
  return A
def crops(guide=True):
  A=join();yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
  # plaster with a leather-like dot pattern: gentle smoothing of the fine texture only, lamps left out
  a8=A.clip(0,255).astype(np.uint8);sm=cv2.bilateralFilter(a8,9,16,5).astype(np.float32);w=poly([(1960,70),(2620,70),(2620,1080),(2200,1120),(2040,900),(1960,760)])&~cv2.dilate(poly([(2060,395),(2280,395),(2330,610),(2190,615),(2190,1130),(2140,1130),(2140,615),(2030,600)]),np.ones((9,9)));w2=poly([(0,860),(660,860),(400,980),(170,1110),(0,1140)])|poly([(20,60),(150,60),(150,700),(20,760)])
  k=cv2.GaussianBlur(w|w2,(0,0),8).astype(np.float32)[...,None]/255*.85;A=A*(1-k)+sm*k
  # guide: the straight tuft lines run on across the plain part of the foot
  if not guide: return A
  src=A.copy()
  for n in(1,2,3):
    dx,dy=172*n,36*n;t=cv2.warpAffine(src,np.float32([[1,0,dx],[0,1,dy]]),(W,H));m=cv2.warpAffine(poly([(322,1062),(500,1090),(497,1118),(480,1135),(300,1110)]),np.float32([[1,0,dx],[0,1,dy]]),(W,H));m=cv2.GaussianBlur(m,(0,0),3).astype(np.float32)[...,None]/255
    fr=(t[...,1:2]>t[...,0:1]*1.0)&(t.mean(2,keepdims=True)>62);A=A*(1-m*fr)+t*m*fr
  return A
if __name__=='__main__':
  A=crops().clip(0,255).astype(np.uint8);cv2.imwrite(S+'k1.png',A);crop('k1.png',(250,980,1010,1407),'in-m1ft.png');crop('k1.png',(1010,870,1770,1440),'in-m1sd.png')
