from go import *
g=cv2.resize(cv2.imread(S+'magazines-1.png'),(2576,1449),interpolation=cv2.INTER_AREA).astype(np.float32);k=1449/1438
def P(q):
  m=np.zeros(g.shape[:2],np.uint8);cv2.fillPoly(m,[np.int32(np.float32(q)*[1,k])],255,cv2.LINE_AA);return m
# iron frame stays on top: dark pixels of the front arch and rails
L=cv2.cvtColor(g.clip(0,255).astype(np.uint8),6)
arch=np.zeros_like(L)
pts=np.int32([(1262,800),(1300,715),(1380,640),(1430,620),(1480,613),(1530,617),(1590,640),(1650,690),(1695,755),(1715,810),(1722,850)]*np.float32([1,k]));cv2.polylines(arch,[pts],False,255,26)
rail=P([(1262,808),(1724,868),(1724,892),(1262,832)])
keep=((np.maximum(arch,rail)>0)&(L<95)).astype(np.uint8);keep=cv2.morphologyEx(keep,cv2.MORPH_CLOSE,np.ones((7,7)));old=g.copy()
def sheet(q,col,g):
  m=P(q).astype(np.float32)[...,None]/255;return g*(1-m)+np.float32(col)*m
ins=P([(1372,600),(1762,622),(1740,870),(1290,822),(1365,700)])
# the back of the sling behind the booklets
b1=[(1452,520),(1712,538),(1706,866),(1440,838)];b2=[(1420,548),(1690,566),(1680,862),(1404,832)]
g=sheet([(1385,690),(1430,690),(1430,835),(1385,830)],(150,190,215),g);g=sheet([(1690,700),(1730,700),(1722,868),(1680,862)],(130,172,198),g)
g=sheet(b1,(186,200,208),g);g=sheet([(x+5,y-5) for x,y in b2],(150,162,170),g);g=sheet(b2,(206,219,226),g)
m=cv2.GaussianBlur(keep.astype(np.float32),(0,0),1)[...,None];g=g*(1-m)+old*m
# cane without the dark print seen through it
y0,y1=int(836*k),int(1020*k);roi=g[y0:y1,1300:1690];hs=cv2.cvtColor(roi.clip(0,255).astype(np.uint8),6);d=((hs<105)).astype(np.uint8);d[:int(14)]=0
d[P([(1300,850),(1690,892),(1690,1010),(1300,955)])[y0:y1,1300:1690]==0]=0;d=cv2.dilate(d,np.ones((5,5)));md=cv2.GaussianBlur(d.astype(np.float32),(0,0),1.5)[...,None];g[y0:y1,1300:1690]=roi*(1-md)+np.float32((120,150,165))*md
b=[920,230,2576,1161.5];o=g[230:1161,920:2576].clip(0,255).astype(np.uint8);cv2.imwrite(S+'mag2-in.png',o);print(o.shape)
