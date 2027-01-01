from go import *
n=cv2.imread(S+'n14.png').astype(np.float32)
# turned edge: one linen colour
A=cv2.cvtColor(n/255,cv2.COLOR_BGR2LAB)
def P(q,f): z=np.zeros((1530,2720),np.uint8);cv2.fillPoly(z,[np.int32(q)],255);return cv2.GaussianBlur(z,(0,0),f).astype(np.float32)/255
ok=1-cv2.GaussianBlur(cv2.dilate(((A[...,1]>7)|(A[...,0]<28)|(A[...,2]>20)).astype(np.float32),np.ones((3,3))),(0,0),1)
up=P([(690,1034),(765,975),(860,946),(965,949),(1185,960),(1200,975),(1460,990),(1480,960),(1560,946),(1780,952),(1900,975),(1990,1046),(1940,1030),(740,1032)],2.5)*ok
for i,t in((1,1.3),(2,8.6)):
  lo=cv2.GaussianBlur(A[...,i]*ok,(0,0),6)/(cv2.GaussianBlur(ok,(0,0),6)+1e-3);A[...,i]+=(t-lo)*up*.9
n=(cv2.cvtColor(A,cv2.COLOR_LAB2BGR)*255).clip(0,255);L=cv2.cvtColor(n.astype(np.float32)/255,cv2.COLOR_BGR2LAB)
g=cv2.resize(cv2.imread(S+'MB0-bed-side-1.png'),(948,530),interpolation=cv2.INTER_AREA).astype(np.float32);G=np.zeros_like(n);G[1000:,120:1068]=g
gn=np.median(n[1330:1480,640:760].reshape(-1,3),0)/np.median(G[1330:1480,640:760].reshape(-1,3),0);print('gain',gn)
k=P([(112,1290),(360,1185),(375,1195),(470,1262),(520,1258),(640,1262),(660,1400),(660,1560),(112,1560)],9)
k[:, :122]=0;fl=P([(112,1100),(345,1100),(300,1330),(150,1560),(112,1560)],6)
g2=G*gn
# the fringe stays in front
z=np.zeros((1530,2720),np.uint8);cv2.fillPoly(z,[np.int32([(376,1232),(400,1205),(470,1170),(482,1238),(452,1262),(440,1300),(402,1302),(404,1262),(376,1250)])],1)
hp=L[...,0]-cv2.GaussianBlur(L[...,0],(0,0),9);f=((z>0)&((L[...,0]>66)|(hp>5))&(L[...,1]<9)).astype(np.uint8);f=cv2.morphologyEx(f,cv2.MORPH_CLOSE,np.ones((5,5)));f=cv2.morphologyEx(f,cv2.MORPH_OPEN,np.ones((3,3)));f=cv2.GaussianBlur(cv2.dilate(f,np.ones((2,2))).astype(np.float32),(0,0),.8)
k=k*(1-f);o=n*(1-k[...,None])+g2*k[...,None];cv2.imwrite(S+'n15.png',o.clip(0,255).astype(np.uint8))
cv2.imwrite(S+'v.png',np.hstack([cv2.resize(crop(S+'n15.png',[120,1050,900,1530]),None,fx=1.6,fy=1.6),cv2.resize(crop(S+'n15.png',[330,1120,630,1420]),(768,768),interpolation=3)]))
L2=cv2.cvtColor((o/255).clip(0,1).astype(np.float32),cv2.COLOR_BGR2LAB);hp=L2[...,0]-cv2.GaussianBlur(L2[...,0],(0,0),9)
k=P([(366,1060),(507,1060),(506,1112),(480,1131),(440,1157),(405,1186),(388,1208),(380,1225),(366,1240)],1.5);g3=G*(np.median(o[1000:1060,380:420].reshape(-1,3),0)/np.median(G[1000:1060,380:420].reshape(-1,3),0))
o=o*(1-k[...,None])+g3*k[...,None]
# cream vase on the left table in the colour it has in MB1
A=cv2.cvtColor((o/255).clip(0,1).astype(np.float32),cv2.COLOR_BGR2LAB);Z=np.load(S+'mb0-masks.npz');v=Z['left_table'].copy();v[972:]=0;v=cv2.GaussianBlur(cv2.erode(v,np.ones((3,3))),(0,0),1).astype(np.float32)/255;A[...,1]-=3.2*v;A[...,2]+=1.8*v
o=(cv2.cvtColor(A,cv2.COLOR_LAB2BGR)*255).clip(0,255).round().astype(np.uint8);cv2.imwrite(S+'n16.png',o);cv2.imwrite(S+'v2.jpg',o,[1,93])
im=lambda b,z=2:cv2.resize(o[b[1]:b[3],b[0]:b[2]],None,fx=z,fy=z,interpolation=3)
cv2.imwrite(S+'x1.png',np.vstack([im([0,640,800,1090]),im([880,660,1680,1110])]));cv2.imwrite(S+'x2.png',np.vstack([im([1800,760,2600,1210]),im([1920,1080,2720,1530])]));cv2.imwrite(S+'x3.png',np.vstack([im([600,380,1400,760]),im([1540,380,2340,760]),im([300,1030,1100,1410])]))
