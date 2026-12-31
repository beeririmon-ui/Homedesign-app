"""empty rooms: ea = small things gone (MB1: throw too); then eb = tray, basket (MB0: throw) gone"""
from lib import *
import rw
from concurrent.futures import ThreadPoolExecutor as T
G=lambda i,s:cv2.GaussianBlur(np.float32(i),(0,0),s)
BX={'mb0':dict(cushion=(1140,740,1600,985),plate=(1190,280,1540,610),sL=(540,510,860,800),sR=(1890,510,2260,800),nv=(610,790,810,1010),cand=(1930,915,2200,1010),sill=(130,690,390,935),pouf=(2210,1215,2720,1530)),
'mb1':dict(cushion=(1220,680,1510,880),plate=(1260,310,1520,550),sL=(900,520,1090,690),sR=(1800,480,2060,740),nv=(905,695,1035,850),cand=(1770,840,2030,945),sill=(445,620,580,795),pouf=(1570,1045,2090,1480),rack=(2180,1190,2520,1530),bt=(190,1100,760,1530),throw=(250,870,1540,1530))}
KEEP={'mb1':[(2070,1230,2255,1330)]}   # lamp foot
def paste(base,edit,boxes,f=26,keep=(),exb=None):
  o=base.copy();e=rw.load(edit);ex=np.zeros((H,W),bool)
  for x0,y0,x1,y1 in list(boxes.values())+list(exb or []): ex[y0+12:y1-12 if y1<H else H,x0+12:x1-12]=1
  Z=rw.fit(base,e,(0,0,W,H),ex=ex,m=0,verbose='whole')
  d=np.zeros((H,W),np.float32)
  for n,(x0,y0,x1,y1) in boxes.items():
    d[y0:y1,x0:x1]=np.maximum(d[y0:y1,x0:x1],rw.window(y1-y0,x1-x0,x0,y0,x1,y1,f))
  # only where something changed, with a wide soft rim
  c=(cv2.GaussianBlur(np.abs(Z-base).max(2),(0,0),2.5)>7).astype(np.uint8);c=cv2.morphologyEx(c,cv2.MORPH_OPEN,np.ones((5,5)));c=G(cv2.dilate(c,np.ones((41,41))),8)
  a=(d*c)
  for k in keep: a*=1-G(k,1.5)
  return o*(1-a[...,None])+Z*a[...,None]
if __name__=='__main__':
  from e2 import *
  a=paste(fr(A+'mb0--v3.png'),fr('mb0-ea-1.png'),BX['mb0'],exb=[(330,1080,540,1320),(2200,360,2500,600)]);wr('E0a.png',a)
  k=np.zeros((H,W),np.float32);cv2.fillPoly(k,[np.int32([(2075,1262),(2150,1240),(2215,1248),(2222,1262),(2246,1310),(2150,1315),(2090,1300)])],1)
  k[380:1262,2030:2300]=1
  b=paste(fr(A+'mb1--v3.png'),fr('mb1-ea-1.png'),BX['mb1'],keep=[k],exb=[(2030,380,2310,1320)]);wr('E1a.png',b)
  show('a.jpg',cv2.resize(a,None,fx=.7,fy=.7,interpolation=3),cv2.resize(b,None,fx=.7,fy=.7,interpolation=3),cols=1)
