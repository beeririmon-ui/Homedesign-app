from p import *
import v2_b2 as vb
k=1.0686
vb.honey('M0B-plants-v2-2.png','b2c.png',[(1540*k,690*k),(2160*k,690*k),(2250*k,1050*k),(2210*k,1400*k),(1500*k,1400*k),(1445*k,1050*k)])
i=cv2.imread(S+'b2c.png');m=np.zeros(i.shape[:2],np.uint8);cv2.ellipse(m,(int(1808*k),int(1072*k)),(26,14),0,0,360,255,-1);cv2.imwrite(S+'b2c.png',cv2.inpaint(i,m,9,cv2.INPAINT_TELEA))
# register on the prepared input, then lay into the frame
_i=cv2.imread(S+'cur11.png');_t=cv2.imread(S+'tb2.png')[990:1282,600:1120];_q=cv2.resize(cv2.imread(S+'b2c.png'),(520,292),interpolation=cv2.INTER_AREA)
_M=np.eye(2,3,dtype=np.float32);_g=lambda z:cv2.cvtColor(z,cv2.COLOR_BGR2GRAY);cc,_M=cv2.findTransformECC(_g(_t),_g(_q),_M,cv2.MOTION_AFFINE,(3,150,1e-6),None,5);print('baskets ecc',cc,_M.round(3).tolist())
_q=cv2.warpAffine(_q,_M,(520,292),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
_c=_i[990:1282,600:1120].astype(np.float32);_m=np.zeros((292,520),np.uint8);cv2.fillPoly(_m,[np.int32([(655,1052),(1080,1052),(1080,1274),(655,1274)])-[600,990]],255)
_r=(cv2.dilate(_m,np.ones((31,31)))>0)&(_m==0);_r[:,:60]=0;_r[:,482:]=0;_gn=np.clip(_c[_r].mean(0)/_q[_r].mean(0),.85,1.18);print('gain',_gn.round(3));_a=cv2.GaussianBlur(_m,(0,0),6)[...,None]/255.
_i=_i.astype(np.float32);_i[990:1282,600:1120]=_c*(1-_a)+_q*_gn*_a;cv2.imwrite(S+'w1.png',_i.clip(0,255).astype(np.uint8))
if 0: ([[(655,1052),(1080,1052),(1080,1274),(655,1274)]],10)
back('w1.png',[1950,450,2500,760],'M0B-wall-R-v2-1.png','w2.png',[[(2012,468),(2215,468),(2240,560),(2240,742),(2012,742)]],f=14)
back('w2.png',[1380,1060,1740,1262],'M0B-table-set-v2-1.png','w3.png',[[(1455,1080),(1590,1080),(1640,1200),(1640,1246),(1450,1246),(1450,1190)]],f=7)
# throw: weave from the new take, light and colour of the approved one
back('w3.png',[1740,1010,2440,1404],'M0B-sofa-R-v2-1.png','w4a.png',[[(2040,1120),(2115,1030),(2200,1025),(2262,1120),(2262,1380),(2256,1400),(1890,1390),(1900,1345),(1960,1200)]],f=6)
A=cv2.imread(S+'w3.png').astype(np.float32);N=cv2.imread(S+'w4a.png').astype(np.float32);M=(cv2.imread(S+'mask-throw.png',0)>0).astype(np.float32)
h=cv2.cvtColor(N.astype(np.uint8),cv2.COLOR_BGR2HSV);M=M*((h[...,0]<17)&(h[...,1]>80)).astype(np.float32);den=np.maximum(cv2.GaussianBlur(M,(0,0),9),.05)[...,None]
B=lambda q:cv2.GaussianBlur(q*M[...,None],(0,0),9)/den
g=np.clip(B(A)/np.maximum(B(N),1),.7,1.35);a=cv2.GaussianBlur(M,(0,0),1)[...,None]*.85;cv2.imwrite(S+'w4.png',(N*(1+(g-1)*a)).clip(0,255).astype(np.uint8))

f=cv2.imread(S+'w4.png').astype(np.float32)
# N2 notch at the tray edge
v=lambda q:np.int32([((1640+(x-876)/6.257)*16,(1195+(y-652)/6.19)*16) for x,y in q])
m=np.zeros(f.shape[:2],np.uint8);cv2.fillPoly(m,[v([(962,876),(985,846),(1020,826),(1066,808),(1100,802),(1100,860),(1000,870)])],255,cv2.LINE_AA,4)
a=(cv2.GaussianBlur(m,(0,0),.5)/255.)[...,None];sh=np.roll(f,(-4,-2),(0,1));gray=cv2.GaussianBlur((f[...,2]-f[...,0]<45).astype(np.float32),(0,0),.7)[...,None];f=f*(1-a*gray)+sh*a*gray
# chroma only: N3 peach rim; lemon edge of the front basket; violet line under the rear basket
l=cv2.cvtColor((f/255).clip(0,1).astype(np.float32),cv2.COLOR_BGR2LAB)
def chroma(P,w,amax=None,amin=None,bmax=None,bmin=None,poly=False,only=None,dl=0):
  m=np.zeros(f.shape[:2],np.uint8)
  cv2.fillPoly(m,[np.int32(P)],255) if poly else cv2.polylines(m,[np.int32(P)],False,255,w,cv2.LINE_AA)
  a=cv2.GaussianBlur(m,(0,0),1.3)/255.
  if only is not None: a=a*cv2.GaussianBlur(only.astype(np.float32),(0,0),.8)
  A=np.clip(l[...,1],amin,amax);B_=np.clip(l[...,2],bmin,bmax);l[...,0]+=a*dl;l[...,1]+=a*(A-l[...,1]);l[...,2]+=a*(B_-l[...,2])
chroma([(1084,1262),(1092,1250),(1120,1238),(1160,1219),(1216,1194),(1243,1184),(1262,1180)],9,amin=-9,amax=2.5,bmin=-9,bmax=7)
chroma([(1034,1185),(1058,1185),(1058,1272),(1020,1280),(1024,1240)],0,amin=8,amax=40,bmin=0,bmax=29,poly=True,only=l[...,2]>20)
chroma([(772,1228),(786,1228),(806,1250),(880,1252),(860,1262),(796,1262),(774,1242)],0,amin=-5,amax=4,bmin=3,bmax=12,poly=True,only=l[...,2]<5)
f=cv2.cvtColor(l,cv2.COLOR_LAB2BGR)*255
# M4 cut shadow edge at y 827: even the low tones between the leaves
x0,y0,x1,y1=632,740,770,905;c=f[y0:y1,x0:x1];s_=c.max(2)-c.min(2);leaf=(((c[...,1]>c[...,2]-4)&(s_>24))|(c.mean(2)<112)).astype(np.uint8);W=1-cv2.dilate(leaf,np.ones((7,7))).astype(np.float32)
L=lambda q,sg:cv2.GaussianBlur(q*W[...,None],(0,0),sg)/np.maximum(cv2.GaussianBlur(W,(0,0),sg),.02)[...,None]
col=np.median(c[(W>0)&(np.arange(y0,y1)[:,None]<800)&(np.arange(x0,x1)[None]<680)],0);cb=np.median(c[(W>0)&(np.arange(y0,y1)[:,None]>880)&(np.arange(x0,x1)[None]<662)],0)
t=np.clip((np.arange(y0,y1)-790)/100,0,1)[:,None,None];mod=col*(1-t)+cb*t;low=L(c,7);z=np.zeros(c.shape[:2],np.float32);z[40:-22,8:-25]=1;z=cv2.GaussianBlur(z,(0,0),9);a=(z*cv2.GaussianBlur(W,(0,0),1.2))[...,None]*.85
occ=.96  # slight shade near the leaves stays
f[y0:y1,x0:x1]=c+a*(mod*occ+(c.mean((0,1))*0)-low)
cv2.imwrite(S+'w5.png',f.clip(0,255).astype(np.uint8))
i=cv2.imread(S+'w5.png');c=lambda x,y,w,h,W,H:cv2.resize(i[y:y+h,x:x+w],(W,H),interpolation=cv2.INTER_CUBIC)
cv2.imwrite(S+'v.jpg',np.vstack([np.hstack([c(640,1000,460,300,1000,652),c(600,690,300,260,752,652)]),np.hstack([c(1060,1160,220,140,876,557),cv2.resize(i[1195:1285,1640:1780],(876,557),interpolation=cv2.INTER_CUBIC)])]))
