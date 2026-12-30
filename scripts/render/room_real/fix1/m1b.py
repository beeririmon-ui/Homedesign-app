from m1a import *
def step(gen='mb1-head-1.png'):
  # all of the redraw, but not the right wall lamp (kept), the plate (kept from view 0)
  P1=[(880,652),(1020,652),(1060,600),(1052,380),(1200,300),(1500,300),(1745,420),(1745,640),(1830,690),(2062,690),(2062,1130),(1960,1110),(1830,1062),(1700,1100),(1560,1000),(1300,900),(1100,858),(900,868),(815,880),(815,835)]
  q=rd('q1.png').astype(np.float32);cv2.imwrite(S+'b1.png',b);back('b1.png',(790,250,2090,1225),gen,'h0.png',P1,f=12)
  A=rd('h0.png').astype(np.float32);
  cen=P('mb1',(-.69,Y,1.05-(445-6-.46*H)*(21.05-Y)/F));m=np.zeros((H,W),np.uint8);cv2.ellipse(m,(int(cen[0]+6),int(cen[1]+4)),(112,122),0,0,360,255,-1);cv2.ellipse(m,(int(cen[0]+60),int(cen[1]+10)),(100,115),0,0,360,255,-1)
  m=cv2.GaussianBlur(m,(0,0),7).astype(np.float32)[...,None]/255;A=A*(1-m)+q*m
  return A
def small(A):
  q=rd('q1.png').astype(np.float32);old=A.copy()
  g_=poly([(1205,700),(1300,700),(1500,695),(1505,730),(1480,860),(1340,858),(1195,846)])  # the redrawn cushion, too large
  duv=poly([(1100,826),(1190,830),(1300,838),(1400,846),(1480,853),(1600,870),(1600,900),(1100,900)])
  m=cv2.GaussianBlur(cv2.bitwise_and(g_,255-duv),(0,0),2.5).astype(np.float32)[...,None]/255;A=A*(1-m)+q*m
  # tray 30x20 and dish 8.5 at true size
  w=poly([(880,806),(1055,806),(1055,850),(880,850)]);T=.54
  mv=poly([(925,700),(982,700),(982,829),(925,829)]);src=A.copy();vm=grab(A.clip(0,255).astype(np.uint8),(918,700,990,836),[(940,722),(965,722),(965,822),(940,822)],'v1.png')
  wl=A[790:806,985:1040].mean((0,1));z=poly([(905,800),(1048,800),(1048,832),(905,832)]);k=cv2.GaussianBlur(z,(0,0),2).astype(np.float32)[...,None]/255;A=A*(1-k)+wl*k
  p=lambda x,y,z_:P('mb1',(x,y,z_))
  top=poly([p(-2.08,Y,T),p(-1.60,Y,T),p(-1.60,Y+.3,T),p(-2.08,Y+.42,T)]);k=cv2.GaussianBlur(top,(0,0),1).astype(np.float32)[...,None]/255;A=A*(1-k)+np.float32([38,50,84])*k
  tr=lambda z_,e=0:[p(-2.04-e,17.73-e,z_),p(-1.76+e,17.73-e,z_),p(-1.76+e,17.92+e,z_),p(-2.04-e,17.92+e,z_)]
  for a_,cl in((tr(T),(30,48,76)),(tr(T+.018),(70,112,160)),(tr(T+.014,-.012),(52,86,128))): k=cv2.GaussianBlur(poly(a_),(0,0),.8).astype(np.float32)[...,None]/255;A=A*(1-k)+np.float32(cl)*k
  k=cv2.GaussianBlur(vm,(0,0),1).astype(np.float32)[...,None]/255;A=A*(1-k)+src*k
  md=grab(rd('u0.png'),(700,945,795,1000),[(728,968),(770,968),(765,980),(730,980)],'cd.png');A=place(A,md,(-1.815,17.87,T+.012),(21.05-17.75)*.92,.92)
  bed=poly([(880,868),(915,850),(960,838),(1010,830),(1100,826),(1100,900),(880,900)]);k=cv2.GaussianBlur(bed,(0,0),1).astype(np.float32)[...,None]/255;return A*(1-k)+old*k
if __name__=='__main__':
  A=small(step());A=A.clip(0,255).astype(np.uint8);cv2.imwrite(S+'h1.png',A);cv2.imwrite(S+'v.jpg',np.vstack([cv2.resize(A[250:1225,790:2090],None,fx=1,fy=1),cv2.resize(A[600:1027,800:1560],(1300,730))]))
