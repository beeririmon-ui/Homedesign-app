from go import *
g=cv2.resize(cv2.imread(S+'left-table-2.png'),(2576,1438),interpolation=cv2.INTER_AREA);H_,W_=g.shape[:2]
P=lambda p:cv2.fillPoly(np.zeros((H_,W_),np.uint8),[np.int32(p)],255)
tray=P([(998,1238),(1010,1215),(1100,1188),(1230,1176),(1450,1178),(1700,1195),(1850,1212),(1906,1236),(1904,1256),(1860,1285),(1760,1318),(1600,1338),(1420,1332),(1230,1310),(1060,1272),(1010,1254)])
tile=P([(1340,1266),(1344,1256),(1490,1206),(1792,1222),(1794,1240),(1640,1289),(1345,1270)])
vase=P([(1206,1240),(1212,1215),(1245,1105),(1166,1020),(1166,940),(1270,870),(1270,810),(1190,790),(1190,715),(1215,650),(1445,600),(1490,680),(1480,760),(1400,770),(1400,870),(1494,940),(1492,1000),(1405,1070),(1450,1205),(1440,1235),(1340,1253),(1230,1250)])
# tray alone: tile and vase foot painted out with its own wood
t=g.copy();s=cv2.resize(t,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA);hm=cv2.dilate(cv2.bitwise_and(cv2.bitwise_or(tile,vase),tray),np.ones((13,13)));hs=(cv2.resize(hm,(s.shape[1],s.shape[0]))>0).astype(np.uint8);vs=(cv2.resize(vase,(s.shape[1],s.shape[0]))>0).astype(np.uint8)
f=cv2.resize(cv2.inpaint(s,np.maximum(hs,vs),5,cv2.INPAINT_TELEA),(W_,H_),interpolation=3);k=cv2.GaussianBlur(hm,(0,0),3)[...,None]/255.;t=(t*(1-k)+f*k)
rs=(cv2.resize(cv2.dilate(tray,np.ones((45,31))),(s.shape[1],s.shape[0]))>0).astype(np.uint8);rs[int(1310/4):]&=(cv2.resize(cv2.dilate(tray,np.ones((25,25))),(s.shape[1],s.shape[0]))>0)[int(1310/4):]
bg=cv2.resize(cv2.inpaint(s,rs,7,cv2.INPAINT_TELEA),(W_,H_),interpolation=3);k=cv2.GaussianBlur(cv2.resize(rs*255,(W_,H_)),(0,0),5)[...,None]/255.;o=g*(1-k)+bg*k
def put(o,img,m,sc,a,b):
  M=np.float32([[sc,0,b[0]-sc*a[0]],[0,sc,b[1]-sc*a[1]]]);i=cv2.warpAffine(img.astype(np.float32),M,(W_,H_),flags=cv2.INTER_AREA);q=cv2.GaussianBlur(cv2.warpAffine(m,M,(W_,H_)),(0,0),1.2)[...,None]/255.;return o*(1-q)+i*q
sh=cv2.GaussianBlur(cv2.warpAffine(tray,np.float32([[.79,0,1440-.79*1452],[0,.79,1272-.79*1257]]),(W_,H_)),(0,0),9)[...,None]/255.;o=o*(1-.35*sh)
vase[cv2.dilate(tile,np.ones((5,5)))>0]=0;vase[1100:1182,1445:]=0
o=put(o,t,tray,.79,(1452,1257),(1440,1262));o=put(o,g,vase,1,(0,0),(0,0));o=put(o,g,tile,.58,(1567,1250),(1600,1256))
cv2.imwrite(S+'left3-in.png',o.clip(0,255).astype(np.uint8));cv2.imwrite(S+'v.png',o.clip(0,255).astype(np.uint8)[500:,700:2300])
