from m0b import *
from m0corner import quadput
u=rd('u0.png').astype(np.float32);b1=b.astype(np.float32)
bbx=lambda m:(lambda ys,xs:(xs.min(),ys.min(),xs.max(),ys.max()))(*np.where(m>0))
def depth(c,p): (x,y,z),t,_,_=C[c];t=math.radians(t);return (np.array(p,float)-[x,y,z])@[-math.sin(t),-math.cos(t),0]
def place(B,m,p,wc,tone=1.,sx=1.):
  """cut mask m of view 0 -> foot point p in view 1, wc = depth in view 0 (true size kept)"""
  x0,y0,x1,y1=bbx(m);U,V=P('mb1',p);s=wc/depth('mb1',p);print(np.round(p,2),'->',round(U),round(V),'scale',round(s,3))
  return put(B,u,cv2.GaussianBlur(m,(0,0),1).astype(np.float32)/255,np.float32([[s*sx,0,U-s*sx*(x0+x1)/2],[0,s,V-s*y1],[0,0,1]]),np.float32([tone]*3))
def poly(p): m=np.zeros((H,W),np.uint8);cv2.fillPoly(m,[np.int32(p)],255);return m
def code_fixes(B):
  # 13: tone step above the left lamp
  L=cv2.GaussianBlur(B.astype(np.float32),(0,0),6)
  return B
def left(B):
  # wipe the old tray group, new table top, tray 30x20, vase, dish
  m=np.zeros((H,W),np.uint8);cv2.rectangle(m,(880,695),(1088,812),255,-1);cv2.fillPoly(m,[np.int32([(860,800),(1088,800),(1088,850),(860,850)])],255)
  w=B[668:696,1015:1080].mean((0,1));l=B[700:830,868:878].mean((0,1));t=np.linspace(0,1,210)[None,:,None];z=B[430:570,1690:1900];wall=np.ones((140,210,3),np.float32)*(l*(1-np.clip(t*2.5,0,1))+w*np.clip(t*2.5,0,1))+(z-cv2.GaussianBlur(z,(0,0),12))*.8
  sh=1;q=B.copy();q[695:835,880:1090]=wall*sh;mm=cv2.GaussianBlur(poly([(880,695),(1088,695),(1088,835),(880,835)]),(0,0),4).astype(np.float32)[...,None]/255;mm[:,1086:]=0;B=B*(1-mm)+q*mm
  T=.54;p=lambda x,y,z:P('mb1',(x,y,z));w0=B[960:1010,1750:1950]
  bed=poly([(900,870),(950,848),(1000,838),(1088,836),(1200,838),(1200,1000),(850,1000),(890,880)]);keep=B.copy()
  top=[p(-2.10,Y,T),p(-1.65,Y,T),p(-1.65,Y+.45,T),p(-2.10,Y+.45,T)]
  B=quadput(B,w0,[(0,0),(200,0),(200,50),(0,50)],top,.95);bot=[p(-2.10,Y+.45,T),p(-1.65,Y+.45,T),p(-1.65,Y+.45,.3),p(-2.10,Y+.45,.3)];B=quadput(B,w0,[(0,0),(200,0),(200,50),(0,50)],bot,.55)
  tr=lambda z,e=0:[p(-2.05-e,17.73-e,z),p(-1.75+e,17.73-e,z),p(-1.75+e,17.93+e,z),p(-2.05-e,17.93+e,z)]
  for q_,cl in((tr(T),(28,42,66)),(tr(T+.02),(62,98,140)),(tr(T+.016,-.010),(48,78,116))):
    k=cv2.GaussianBlur(cv2.resize(poly(np.float32(q_)),(W,H)),(0,0),.8).astype(np.float32)[...,None]/255;B=B*(1-k)+np.float32(cl)*k
  mv=grab(rd('u0.png'),(615,800,735,995),[(645,840),(690,840),(690,960),(650,960)],'cv.png');md=grab(rd('u0.png'),(700,945,795,1000),[(728,968),(770,968),(765,980),(730,980)],'cd.png')
  B=place(B,mv,(-1.965,17.80,T+.012),21.05-17.75,.95);B=place(B,md,(-1.81,17.86,T+.012),21.05-17.75,.92)
  k=cv2.GaussianBlur(bed,(0,0),1.5).astype(np.float32)[...,None]/255;return B*(1-k)+keep*k
def right(B):
  T=.54;p=lambda x,y,z:P('mb1',(x,y,z));old=B.copy()
  # wall instead of the old candlesticks and the old outer edge of the table
  s=old[700:840,1790:2010];m=cv2.GaussianBlur(poly([(1795,845),(2045,845),(2045,925),(1795,925)]),(0,0),4).astype(np.float32)[...,None]/255;q=B.copy();q[800:940,1790:2010]=s[::-1];q[800:940,2010:2050]=old[700:840,2010:2050][::-1];B=B*(1-m)+q*m
  e=old[915:1200,2042:2090][:,::-1];m=cv2.GaussianBlur(poly([(1996,915),(2042,915),(2042,1200),(1996,1200)]),(0,0),2).astype(np.float32)[...,None]/255;q=B.copy();q[915:1200,1994:2042]=e;B=B*(1-m)+q*m
  X0,X1=.25,.70
  B=quadput(B,old,[(1770,925),(1960,930),(1950,948),(1740,934)],[p(X0,Y,T),p(X1,Y,T),p(X1,Y+.45,T),p(X0,Y+.45,T)],.95)
  fr=lambda x,z:p(x,Y+.45,z);B=quadput(B,old,[(1733,934),(1980,951),(1980,1138),(1742,1100)],[fr(X0,T),fr(X1,T),fr(X1,.21),fr(X0,.21)])
  B=quadput(B,old,[(1981,951),(2036,921),(2036,1130),(1981,1138)],[fr(X1,T),p(X1,Y,T),p(X1,Y,.18),fr(X1,.21)])
  for bx,x in(((1955,930,2070,1000),.44),((1955,930,2070,1000),.635)):
    x0,y0,x1,y1=bx;c=x0+45;mc=grab(rd('u0.png'),bx,[(c-25,982),(c+25,982),(c+8,958),(c+6,945),(c-6,945),(c-8,958)],'cc.png');B=place(B,mc,(x+.03,17.86,T),21.05-17.76,.95,.95)
  over=poly([(1600,880),(1700,905),(1732,931),(1737,970),(1750,1030),(1768,1086),(1600,1200)]);pf=poly([(1590,1160),(1700,1105),(1826,1068),(1950,1110),(2052,1148),(2052,1400),(1590,1400)])
  hb=poly([(1600,700),(1764,700),(1764,912),(1600,912)])
  k=cv2.GaussianBlur(cv2.max(cv2.max(over,pf),hb),(0,0),1.2).astype(np.float32)[...,None]/255;return B*(1-k)+old*k
def wallwarp(plane,x0,x1,z0,z1,low=None):
  low=low or plane;q=[(x0,low,z0),(x1,low,z0),(x1,plane,z1),(x0,plane,z1)];M=cv2.getPerspectiveTransform(np.float32([P('mb0',p) for p in q]),np.float32([P('mb1',p) for p in q]));return M,cv2.warpPerspective(u,M,(W,H),flags=cv2.INTER_AREA).clip(0,255)
def plate(B):
  M,w=wallwarp(Y,-1.6,.2,1.2,2.2);zc=1.05-(445-6-.46*H)*(21.05-Y)/F
  c=[P('mb1',(-.69+.225*math.cos(t),Y,zc+.225*math.sin(t))) for t in np.linspace(0,6.28,60)];m=cv2.GaussianBlur(poly(c),(0,0),5).astype(np.float32)[...,None]/255
  rg=(cv2.dilate((m[...,0]>.5).astype(np.uint8),np.ones((41,41)))>0)&(m[...,0]<.05);g_=B[rg].mean(0)/w[rg].mean(0);print('plate gain',g_);return B*(1-m)+w*np.clip(g_,.8,1.2)*m
def pillows(B,pl=17.65):
  q=[(-1.5,17.78,.65),(.1,17.78,.65),(.1,pl,.93),(-1.5,pl,.93)];d=np.float32([P('mb1',p) for p in q]);d[0,1]+=26;d[1,1]+=44;M=cv2.getPerspectiveTransform(np.float32([P('mb0',p) for p in q]),d);w=cv2.warpPerspective(u,M,(W,H),flags=cv2.INTER_AREA).clip(0,255)
  # wipe the old pillows with the headboard of view 0, raise the duvet top a little so that it meets the pillows
  hw=wallwarp(17.72,-1.6,.22,.7,1.1)[1];hm=cv2.GaussianBlur(poly([(1115,682),(1722,682),(1722,915),(1115,850)]),(0,0),3).astype(np.float32)[...,None]/255;hw[:,:,:]=np.where((np.mgrid[0:H,0:W][0]>748)[...,None],np.float32([20,24,38]),hw)
  yy,xx=np.mgrid[0:H,0:W].astype(np.float32);dy=np.interp(xx,[1090,1700],[18,34]).astype(np.float32);k=np.clip((985-yy)/110,0,1);sh=cv2.remap(B.astype(np.float32),xx,yy+dy*k,cv2.INTER_LINEAR)
  duv=poly([(1060,842),(1140,842),(1200,850),(1300,862),(1400,880),(1500,892),(1600,903),(1672,914),(1690,935),(1700,1010),(1060,900)]);dm=cv2.GaussianBlur(cv2.remap(duv,xx,yy+dy*k,cv2.INTER_LINEAR),(0,0),1.5).astype(np.float32)[...,None]/255
  src=[(962,774),(1000,770),(1360,772),(1372,790),(1380,768),(1500,782),(1786,775),(1780,900),(1783,932),(1640,932),(1590,948),(1540,935),(1400,928),(1230,930),(960,928),(968,860)]
  m=cv2.GaussianBlur(cv2.warpPerspective(poly(src),M,(W,H)),(0,0),1.2).astype(np.float32)[...,None]/255
  B=B*(1-hm)+hw*hm;B=B*(1-dm)+sh*dm;B=B*(1-m*(1-0))+w*m;return B
def pillows_old(B,pl=17.65):
  M,w=wallwarp(pl,-1.5,.1,.65,.93,17.78);src=[(962,774),(1000,770),(1360,772),(1372,790),(1380,768),(1500,782),(1786,775),(1800,800),(1780,900),(1783,925),(1640,930),(1590,948),(1540,935),(1400,925),(1230,930),(960,925),(968,860)]
  m=poly(src);m=cv2.GaussianBlur(cv2.warpPerspective(m,M,(W,H)),(0,0),1.5).astype(np.float32)[...,None]/255
  hw=wallwarp(17.74,-1.6,.22,.8,1.1)[1];hm=cv2.GaussianBlur(poly([(1140,662),(1722,668),(1700,905),(1500,900),(1130,840)]),(0,0),4).astype(np.float32)[...,None]/255
  return B,w,m,hw,hm
if __name__=='__main__':
  B=plate(right(left(b1)));B=pillows(B);cv2.imwrite(S+'q1.png',B.clip(0,255).astype(np.uint8));B=B.astype(np.uint8);cv2.imwrite(S+'v.jpg',np.hstack([cv2.resize(B[640:900,800:1120],None,fx=2.5,fy=2.5),cv2.resize(B[780:1213,1580:2113],None,fx=1.5,fy=1.5)]));cv2.imwrite(S+'w.jpg',B[280:980,1050:1850])
