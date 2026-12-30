from m1k import *
import m1a
E1,E0=done();cv2.imwrite(S+'x0.png',E0)
c=(985+621*.601,260+306*.601);ell=lambda r:[(c[0]+r*math.cos(t),c[1]+r*math.sin(t)) for t in np.linspace(0,6.28,60)]
back('x0.png',(985,260,1753,692),'mb0-plate-2.png','x0p.png',ell(122),f=8)
E0=rd('x0p.png');m1a.u=E0.astype(np.float32);
import builtins
# the same plate, with the same light, in view 1
q=[(-1.6,Y,1.2),(.2,Y,1.2),(.2,Y,2.2),(-1.6,Y,2.2)];M=cv2.getPerspectiveTransform(np.float32([P('mb0',p) for p in q]),np.float32([P('mb1',p) for p in q]))
w=cv2.warpPerspective(cv2.GaussianBlur(E0,(0,0),.7),M,(W,H),flags=cv2.INTER_LINEAR).astype(np.float32);pts=cv2.perspectiveTransform(np.float32([ell(111)]),M)[0]
A=E1.astype(np.float32);m=cv2.GaussianBlur(poly(pts),(0,0),2).astype(np.float32)[...,None]/255
rg=poly(pts)>0;o=A[rg].mean(0);g_=np.clip(o/w[rg].mean(0),.94,1.06);print('gain',g_);A=A*(1-m)+w*g_*m;E1=A.clip(0,255).astype(np.uint8)
for n,i in(('mb0--v2.png',E0),('mb1--v2.png',E1)):
  assert not os.path.exists(OUT+n) or 'again' in sys.argv,n;cv2.imwrite(OUT+n,i)
b0,b1_=cv2.imread(OUT+'mb0.png'),cv2.imread(OUT+'mb1.png')
T=[('MB0 plate and niche',0,(1100,270,1640,630)),('MB0 olive cushion',0,(1120,730,1660,1090)),('MB0 lamp',0,(1880,520,2300,800)),('MB0 floor corner',0,(2180,1000,2720,1360)),('MB1 cushion, pillows',1,(1120,640,1660,1000)),('MB1 tray, vase, dish',1,(800,640,1160,880)),('MB1 nightstand, candlesticks',1,(1720,820,2140,1100)),('MB1 bed and bench',1,(200,960,1100,1560-1)),('MB1 bed side',1,(1000,860,1720,1340)),('MB1 sill vase',1,(400,590,640,750+0)),('MB1 plate',1,(1220,300,1580,540)),('MB1 wall above lamp',1,(900,40,1260,280))]
R_=[]
for t,v,(x0,y0,x1,y1) in T:
  y1=min(y1,H);r=[]
  for i in((b0,E0) if v==0 else (b1_,E1)): c_=i[y0:y1,x0:x1];r.append(cv2.resize(c_,(840,560),interpolation=cv2.INTER_CUBIC) if 0 else cv2.copyMakeBorder(cv2.resize(c_,None,fx=min(840/c_.shape[1],560/c_.shape[0]),fy=min(840/c_.shape[1],560/c_.shape[0]),interpolation=cv2.INTER_CUBIC),0,0,0,0,cv2.BORDER_CONSTANT))
  r=[cv2.copyMakeBorder(k,0,560-k.shape[0],0,840-k.shape[1],cv2.BORDER_CONSTANT,value=(40,40,40)) for k in r];p=np.hstack([r[0],np.zeros((560,8,3),np.uint8),r[1]]);p=cv2.copyMakeBorder(p,34,8,4,4,cv2.BORDER_CONSTANT,value=(255,255,255));cv2.putText(p,t+'   before | after',(8,24),0,.7,(0,0,0),2);R_.append(p)
cv2.imwrite(OUT+'fix1-before-after-x2.jpg',np.vstack([np.hstack(R_[k:k+2]) for k in range(0,12,2)]),[1,88])
