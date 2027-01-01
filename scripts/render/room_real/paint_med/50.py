"""Cutouts of the painted products of MB1 (the large generated crops, the room's own light) for the MB0 collage -> paint-med/pcut/<key>.png. $0"""
from go import *
os.makedirs(S+'pcut',exist_ok=True)
def gc(src,box,key,holes=(),ins=None,n=8,cutbelow=None,rm=(),sym=None):
  """grabCut in box (shares of the 2576x1438 view), true holes stay open only where listed"""
  im=cv2.resize(cv2.imread(S+src),(2576,1438),interpolation=cv2.INTER_AREA);x0,y0,x1,y1=box;p=40;X0,Y0=max(0,x0-p),max(0,y0-p);c=im[Y0:y1+p,X0:x1+p];m=np.full(c.shape[:2],0,np.uint8);m[y0-Y0:y1-Y0,x0-X0:x1-X0]=3
  f=lambda q:np.int32(q)-[X0,Y0]
  if ins: 
    for q in ins: cv2.fillPoly(m,[f(q)],1)
  for q in rm: cv2.fillPoly(m,[f(q)],0)
  cv2.grabCut(c,m,None,np.zeros((1,65)),np.zeros((1,65)),n,cv2.GC_INIT_WITH_MASK);a=((m==1)|(m==3)).astype(np.uint8);a=cv2.morphologyEx(a,cv2.MORPH_OPEN,np.ones((5,5)));k,l,st,_=cv2.connectedComponentsWithStats(a);a=(l==1+st[1:,4].argmax()).astype(np.uint8)
  cs,_=cv2.findContours(a,cv2.RETR_EXTERNAL,2);a=cv2.drawContours(np.zeros_like(a),cs,-1,1,-1)
  if sym is not None:
    ax=sym-X0;h=np.zeros_like(a);xs=np.arange(a.shape[1]);mx=np.round(2*ax-xs).astype(int);ok=(mx>=0)&(mx<a.shape[1]);h[:,ok]=a[:,mx[ok]];ys=np.where(a.any(1))[0];cuty=int(ys[0]+.86*(ys[-1]-ys[0]));b=a|h;b[cuty:]=(a&h)[cuty:];a=b
  for q in holes: cv2.fillPoly(a,[f(q)],0)
  a=(cv2.GaussianBlur(a.astype(np.float32),(0,0),3)>.5).astype(np.uint8);a=cv2.GaussianBlur(cv2.erode(a,np.ones((3,3))).astype(np.float32),(0,0),1.2);ys,xs=np.where(a>.5);r=np.s_[ys.min():ys.max()+1,xs.min():xs.max()+1];o=np.dstack([c[r],(a[r]*255).astype(np.uint8)]);cv2.imwrite(S+f'pcut/{key}.png',o);global LAST;LAST=(X0+xs.min(),Y0+ys.min());print(key,o.shape,LAST);return o
def hand(src,outs,holes,key):
  im=cv2.resize(cv2.imread(S+src),(2576,1438),interpolation=cv2.INTER_AREA);a=np.zeros(im.shape[:2],np.uint8)
  for q in outs: cv2.fillPoly(a,[np.int32(q)],255)
  for q in holes: cv2.fillPoly(a,[np.int32(q)],0)
  a=((cv2.GaussianBlur(a,(0,0),4)>127)*255).astype(np.uint8);a=cv2.GaussianBlur(a,(0,0),1.3);ys,xs=np.where(a>127);r=np.s_[ys.min():ys.max()+1,xs.min():xs.max()+1];o=np.dstack([im[r],a[r]]);cv2.imwrite(S+f'pcut/{key}.png',o);v=im.copy();c,_=cv2.findContours((a>127).astype(np.uint8),cv2.RETR_CCOMP,2);cv2.drawContours(v,c,-1,(0,0,255),1);V.append(cv2.resize(v[max(0,ys.min()-20):ys.max()+20,max(0,xs.min()-20):xs.max()+20],None,fx=1.6,fy=1.6));return o
V=[]
L_=[]
L_.append(hand('wall-R-1.png',[[(137,696),(150,690),(255,690),(264,696),(264,708),(278,717),(296,740),(302,775),(300,820),(290,900),(278,970),(272,1002),(258,1014),(200,1018),(160,1015),(148,1003),(140,980),(125,935),(110,880),(100,830),(98,790),(104,750),(118,725),(136,712)]],[],'shelfL'))
L_.append(gc('wall-R-1.png',(922,678,1096,1010),'amphS',ins=[[(985,720),(1045,720),(1040,820),(1075,870),(1030,930),(1055,995),(965,995),(985,930),(945,890),(985,830)]],holes=[[(957,748),(972,745),(978,752),(976,775),(962,776),(953,766)],[(1060,728),(1072,724),(1080,735),(1076,750),(1060,753)]]))
L_.append(hand('left-table-1.png',[[(308,262),(320,252),(490,252),(502,262),(498,276),(492,290),(520,318),(540,352),(551,400),(549,440),(540,490),(514,572),(492,630),(480,651),(440,660),(370,660),(333,651),(320,636),(301,596),(277,530),(260,470),(255,410),(262,365),(285,322),(314,290),(314,276)],[(312,296),(285,296),(262,302),(246,320),(240,343),(246,372),(256,392),(300,392)],[(498,298),(525,299),(548,304),(562,320),(567,343),(562,372),(563,396),(510,392)]],[[(285,311),(268,314),(257,328),(253,346),(259,368),(270,344)],[(524,312),(540,316),(551,328),(554,346),(547,368),(536,344)]],'sill1'))
L_.append(gc('right-table-1.png',(1060,424,1375,938),'jug',ins=[[(1140,450),(1255,450),(1250,510),(1310,600),(1270,900),(1130,900),(1085,620),(1150,520)]],holes=[[(1280,462),(1325,459),(1348,490),(1340,560),(1331,566),(1306,530),(1269,495)]]))
L_.append(hand('right-table-1.png',[[(1428,655),(1440,643),(1585,643),(1596,660),(1591,722),(1626,748),(1646,782),(1654,820),(1652,855),(1638,890),(1607,945),(1560,963),(1470,963),(1439,948),(1402,893),(1384,845),(1381,810),(1386,778),(1403,745),(1438,722),(1440,690)]],[],'jar'))
L_.append(gc('cushion-1.png',(588,468,1532,970),'cushion',rm=[[(1545,575),(1500,660),(1445,780),(1392,975),(1545,985)]],ins=[[(800,500),(960,560),(1480,580),(1400,800),(1340,930),(1000,870),(640,850),(740,640)]]))
# the group on the left table, by its drawn outlines
g=cv2.resize(cv2.imread(S+'left-table-3c.png'),(2576,1438),interpolation=cv2.INTER_AREA);m=np.zeros(g.shape[:2],np.uint8)
cv2.fillPoly(m,[np.int32([(1083,1248),(1095,1232),(1150,1215),(1210,1206),(1450,1204),(1620,1212),(1750,1228),(1795,1245),(1797,1262),(1760,1288),(1680,1312),(1560,1326),(1430,1326),(1260,1308),(1130,1282),(1090,1264)])],255)
z=gc('left-table-3c.png',(1160,600,1500,1256),'amphT',ins=[[(1260,660),(1410,630),(1400,780),(1400,880),(1470,950),(1400,1060),(1430,1210),(1230,1220),(1260,1100),(1190,980),(1280,870)]],rm=[[(1404,785),(1500,785),(1500,905),(1470,900),(1404,862)],[(1414,1078),(1510,1020),(1510,1210),(1462,1210)]],holes=[[(1243,735),(1258,742),(1262,772),(1248,782),(1234,772),(1230,752)]]);mz=np.zeros(g.shape[:2],np.uint8);ZX,ZY=LAST;mz[ZY:ZY+z.shape[0],ZX:ZX+z.shape[1]]=(z[...,3]>127)*255;m=np.maximum(m,mz)
a=cv2.GaussianBlur(m,(0,0),1.5);ys,xs=np.where(a>127);r=np.s_[ys.min():ys.max()+1,xs.min():xs.max()+1];o=np.dstack([g[r],a[r]]);cv2.imwrite(S+'pcut/group.png',o);L_.append(o);print('group',o.shape,xs.min(),ys.min())
T=[]
for o in L_:
  z=460/max(o.shape[:2]);o=cv2.resize(o,None,fx=z,fy=z,interpolation=cv2.INTER_AREA);t=np.full((470,470,3),(60,160,90),np.uint8);q=o[...,3:]/255.;t[:o.shape[0],:o.shape[1]]=t[:o.shape[0],:o.shape[1]]*(1-q)+o[...,:3]*q;T.append(t)
T.append(np.zeros_like(T[0]));cv2.imwrite(S+'v.png',np.vstack([np.hstack(T[:4]),np.hstack(T[4:8])]))
im=cv2.imread('/home/user/homedesign-app/assets/renders/fb119-rooms-2026-12-18/master/plate-mediterranean-master-MB0.jpg');F=cv2.resize(cv2.imread('/home/user/homedesign-app/assets/renders/room-whole-b1-2026-12-30/mediterranean-master--v2.png'),(2720,1530));cv2.imwrite(S+'v2.jpg',np.hstack([cv2.resize(F,(1360,765)),cv2.resize(im,(1360,765))]))

h=max(v.shape[0] for v in V);cv2.imwrite(S+'v3.png',np.hstack([cv2.copyMakeBorder(v,0,h-v.shape[0],0,0,0) for v in V]))
