# painted magazine holder cutout -> pcut/mag.png
from go import *
g=cv2.resize(cv2.imread(S+'magazines-2.png'),(2576,1438),interpolation=cv2.INTER_AREA);L=g.max(2);m=np.zeros(L.shape,np.uint8)
def P(q,v=1,t=None):
  t=np.zeros_like(m) if t is None else t;cv2.fillPoly(t,[np.int32(q)],v);return t
z=P([(640,560),(650,440),(750,270),(900,190),(1060,190),(1250,260),(1365,430),(1382,600),(1350,1185),(1262,1345),(1225,1345),(1205,1240),(900,1175),(650,1145),(560,1225),(530,1215),(522,900),(530,760)])
up=np.zeros_like(m);up[:900]=1;m[(L<112)&(z>0)&(up>0)]=1;m[(L<62)&(z>0)&(up==0)]=1
m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((7,7)))
for q in [[(1338,1120),(1420,1120),(1420,1345),(1256,1345),(1262,1300)],[(1190,1245),(1236,1245),(1234,1345),(1190,1345)],[(480,880),(522,880),(545,1225),(480,1225)],[(612,1150),(900,1185),(1190,1245),(1190,1345),(560,1345),(566,1222)]]: m[P(q)>0]=0
for q in [[(776,443),(1233,481),(1233,522),(1284,531),(1240,1005),(732,938)],[(582,938),(1196,1026),(1196,1234),(900,1182),(612,1140),(588,1070)],[(1284,612),(1305,612),(1300,1000),(1275,1150),(1235,1228),(1215,1228),(1230,1000)],[(715,560),(766,560),(735,938),(708,934)]]: P(q,1,m)
n,l,st,_=cv2.connectedComponentsWithStats(m);m=(l==1+st[1:,4].argmax()).astype(np.uint8)
a=cv2.GaussianBlur((m*255).astype(np.uint8),(0,0),1);ys,xs=np.where(a>127);r=np.s_[ys.min():ys.max()+1,xs.min():xs.max()+1];cv2.imwrite(S+'pcut/mag.png',np.dstack([g[r],a[r]]));q=a[r][...,None]/255.;cv2.imwrite(S+'v3.png',(g[r]*q+np.float32([60,160,90])*(1-q)).astype(np.uint8)[::2,::2])
