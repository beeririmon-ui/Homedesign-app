from m1c import *
def qp(A,src,sq,dq,shade=1.,f=1.5):
  sq=np.float32(sq);dq=np.float32(dq);M=cv2.getPerspectiveTransform(sq,dq);w=cv2.warpPerspective(src.astype(np.float32),M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
  m=cv2.GaussianBlur(poly(dq),(0,0),f).astype(np.float32)[...,None]/255;return A*(1-m)+np.clip(w*np.float32(shade),0,255)*m
def bed():
  cv2.imwrite(S+'h3.png',two());back('h3.png',(1140,640,1580,888),'mb1-cush-1.png','h4.png',[(1168,668),(1552,668),(1552,872),(1168,850)],f=8)
  A=rd('h4.png').astype(np.float32);o=A.copy()
  # 1 bench top: planks over the old throw
  bl,br,fr_,fl=(105,1108),(893,1213),(592,1345),(-40,1165)
  L=lambda p,q,t:(p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t)
  bq=lambda a_,b_:[L(bl,br,a_),L(bl,br,b_),L(fl,fr_,b_),L(fl,fr_,a_)]
  bench=qp(A,o,bq(.70,.98),bq(.44,.72));bench=qp(bench,o,bq(.70,.98)[::-1] if 0 else bq(.02,.22),bq(.20,.46))
  # front rail and the space under it, from the free right part
  A=bench;A=qp(A,o,[(500,1318),(590,1343),(590,1400),(500,1372)],[(215,1238),(505,1320),(505,1374),(215,1290)]);A=qp(A,o,[(380,1500),(500,1520),(500,1528),(380,1528)],[(225,1290),(480,1370),(480,1528),(225,1528)],.8)
  # 2 foot of the bed behind the bench: stripes from the free left part
  foot=poly([(560,1060),(700,1010),(940,1080),(900,1215),(600,1180),(480,1145),(420,1130)]);w=cv2.warpPerspective(o,cv2.getPerspectiveTransform(np.float32([(400,1040),(590,1072),(560,1120),(380,1095)]),np.float32([(520,1040),(960,1130),(930,1250),(460,1140)])),(W,H),flags=cv2.INTER_CUBIC)
  m=cv2.GaussianBlur(foot,(0,0),3).astype(np.float32)[...,None]/255;fo=A*(1-m)+w.clip(0,255)*m
  bm=cv2.GaussianBlur(poly([(-40,1165),(105,1108),(240,1090),(893,1213),(893,1290),(592,1420),(-40,1240)]),(0,0),1.5).astype(np.float32)[...,None]/255;A=fo*(1-bm)+A*bm
  # 3 green blanket: the cloth of view 0, laid whole across the bed, 150 cm wide, side drop kept
  top=[(712,868),(1480,975),(1130,1210),(385,1030)]
  A=qp(A,u,[(720,1040),(1840,1040),(2080,1275),(560,1275)],top,1.0,2)
  # front hang and side drop: view 1 cloth, toned to the green of view 0, the throw covered by its own neighbour strip
  gr=o.copy();gr=qp(gr,o,[(1385,1040),(1480,1160),(1500,1255),(1420,1290)],[(1230,1030),(1420,1130),(1450,1290),(1290,1420)],1,3)
  side=poly([(1120,1195),(1300,1080),(1480,968),(1545,1100),(1590,1250),(1480,1290),(1400,1330),(1290,1420),(1235,1420),(1150,1290),(1080,1225)]);front=poly([(880,1135),(1150,1200),(1160,1290),(1040,1240),(860,1170)])
  k=u[1060:1200,1900:2050].reshape(-1,3).mean(0)/o[1080:1200,1420:1490].reshape(-1,3).mean(0);print('green tone',k)
  m=cv2.GaussianBlur(cv2.max(side,front),(0,0),2).astype(np.float32)[...,None]/255;A=A*(1-m)+np.clip(gr*np.clip(k,.6,1.1),0,255)*m
  # 4 mustard throw: listing photo of the folded throw, folded once, over the middle of the bench, hanging over the front
  v=cv2.imread(S+'ref/must-7.img').astype(np.float32);hh=cv2.cvtColor(v.astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32);y0=cv2.imread(S+'ref/must-0.img');mu=np.float32([58,146,204]);col=(hh/ max(1,np.percentile(hh[200:500,200:500],75)))[...,None]*mu
  K=v.shape[1]/280;c=[(x*K,y*K) for x,y in((8,115),(140,8),(262,140),(108,250))]
  A=qp(A,col.clip(0,255),c,[L(bl,br,.36),L(bl,br,.62),L(fl,fr_,.62),L(fl,fr_,.36)],.8,1.2)
  A=np.where((poly([(410,1130),(560,1130),(900,1195),(893,1214),(440,1152)])>0)[...,None]&(A[...,2:3]>A[...,0:1]*2.6),np.float32([70,86,104]),A)
  a1,a2=L(fl,fr_,.36),L(fl,fr_,.62);A=qp(A,col.clip(0,255),[c[0],c[1],c[2],c[3]],[a1,a2,(a2[0]+4,a2[1]+135),(a1[0]+4,a1[1]+140)],.55,1.2)
  return A
if __name__=='__main__':
  A=bed().clip(0,255).astype(np.uint8);cv2.imwrite(S+'h5.png',A);crop('h5.png',(0,770,1776,1530),'in-m1b.png')
