"""Inputs of the two redraws after QA of MB0, by geometry from MB1 v2. $0. -> w1in.png (window), b1in.png (bed)"""
import sys;sys.path.insert(0,'/home/user/homedesign-app/scripts/render/room_real/collage')
import med
from go import *
a,b=med.C['MB0'],med.C['MB1'];O=R+'assets/renders/room-real-med-master-2027-01-01/';m=cv2.imread(O+'mb1--v2.png');n=cv2.imread(O+'mb0.png').astype(np.float32);Y,X=np.mgrid[:1530,:2720].astype(np.float32)
def P(q,f=0):
  z=np.zeros((1530,2720),np.uint8);cv2.fillPoly(z,[np.int32(q)],255);z=z.astype(np.float32)/255;return cv2.GaussianBlur(z,(0,0),f) if f else z
# ---- P1
def jarmask():
  j=cv2.imread(S+'pcut/sill1.png',-1);h=int(187*.92);w=round(j.shape[1]*h/j.shape[0]);j=cv2.resize(j,(w,h),interpolation=cv2.INTER_AREA);z=np.zeros((1530,2720),np.float32);z[904-h+9:904+9,205-w//2:205-w//2+w]=j[...,3]/255.;return z
j=cv2.imread(S+'pcut/sill1.png',-1)[...,3];JM=np.zeros((1530,2720),np.float32);JM[732:915,134:279]=cv2.resize(j,(145,183),interpolation=cv2.INTER_AREA)/255.
src=m.copy();jb=src[640:770,600:722]           # boards behind the jar of MB1: the same boards from above
up=m[640-128:770-128,600:722];zz=np.zeros((130,122),np.float32);cv2.ellipse(zz,(67,72),(52,68),0,0,360,1,-1);zz[:, :44]=0;zz=cv2.GaussianBlur(zz,(0,0),1.5)[...,None];src[640:770,600:722]=(jb*(1-zz)+up*zz).astype(np.uint8)
H=cv2.getPerspectiveTransform(np.float32([(646.5,243),(757,233),(757,750),(646.5,748)]),np.float32([(138,234),(331,227),(331,886),(138,882)]));W=cv2.warpPerspective(src,H,(2720,1530),flags=cv2.INTER_CUBIC).astype(np.float32)
k=P([(139,234),(331,227),(331,885),(139,881)],.8);k*=1-cv2.GaussianBlur(cv2.dilate(JM,np.ones((3,3))),(0,0),.8);w1=n*(1-k[...,None])+W*k[...,None]
ML=cv2.cvtColor((m/255).astype(np.float32),cv2.COLOR_BGR2LAB);cr=np.median(ML[300:420,634:641].reshape(-1,3),0);bar=np.median(ML[478:488,570:625].reshape(-1,3),0);print('cream frame of MB1',cr,bar)
fr=P([(-5,150),(60,185),(138,232),(139,886),(-5,935),(-5,905),(108,872),(105,236),(-5,178)],1)*(1-k);A=cv2.cvtColor((w1/255).astype(np.float32),cv2.COLOR_BGR2LAB);sel=fr*np.clip((A[...,2]-3)/5,0,1)
mL=np.median(A[...,0][(sel>.5)]);print('frame L',mL);A[...,0]=A[...,0]*(1-sel)+np.clip(78+.55*(A[...,0]-mL),45,92)*sel
for i in(1,2): A[...,i]=A[...,i]*(1-sel)+(bar[i]*.5+cr[i]*.5)*sel
w1=cv2.cvtColor(A,cv2.COLOR_LAB2BGR)*255;cv2.imwrite(S+'w1in.png',w1.clip(0,255).astype(np.uint8));np.save(S+'jm.npy',JM.astype(np.float16))
# ---- P2-P4
g=m;tb=lambda q:np.float32(q)
prof=[(19.28,.555),(19.50,.55),(19.58,.535),(19.64,.505),(19.68,.45),(19.69,.38),(19.69,.34)];B=np.zeros((1530,2720,3),np.float32);Bm=np.zeros((1530,2720),np.float32);x0,x1=-1.645,.245
for (y0,z0),(y1,z1) in zip(prof,prof[1:]):
  for i in range(10):
    u,v=x0+(x1-x0)*i/10,x0+(x1-x0)*(i+1)/10;q=np.array([[u,y0,z0],[v,y0,z0],[v,y1,z1],[u,y1,z1]]);sx=lambda c:np.c_[-1.40+(c[:,0]+1.645)/1.89*1.52,np.interp(c[:,1],[19.28,19.5,19.69],[19.56,19.60,19.70]),c[:,2]-.045]
    h=cv2.getPerspectiveTransform(tb(b.px(sx(q))),np.float32(a.px(q)));t=cv2.warpPerspective(g,h,(2720,1530),flags=cv2.INTER_CUBIC);mk=np.zeros((1530,2720),np.uint8);cv2.fillConvexPoly(mk,np.int32(np.round(a.px(q))),255);mk=cv2.dilate(mk,np.ones((3,3)));B[mk>0]=t[mk>0];Bm[mk>0]=1
sil=[(690,1036),(560,1128),(386,1250),(262,1342),(212,1386),(184,1430),(174,1480),(172,1540),(2548,1540),(2546,1480),(2536,1430),(2508,1386),(2458,1342),(2334,1250),(2160,1128),(2030,1036)]
SM=P(sil,1.2);o=n.copy();cz=P([(376,1105),(506,1105),(506,1150),(440,1225),(376,1262)],2)[...,None];o=o*(1-cz)+np.roll(n,104,0)*cz;lin=n[1275:1330,700:1100];c=np.median(m[1060:1130,700:950].reshape(-1,3),0);print('linen',c)
base=np.zeros_like(n)+c*np.float32(1.18);k=SM*np.clip((Y-1034)/8,0,1);o=o*(1-k[...,None])+base*k[...,None]
cv2.imwrite(S+'t.png',B.astype(np.uint8))
k=cv2.GaussianBlur(cv2.erode(Bm,np.ones((9,9))),(0,0),4)*SM*np.clip((Y-1195)/15,0,1);o=o*(1-k[...,None])+B*k[...,None]
# towel: the painted one, on its true place, 168 cm of stripes + 2 x 8 cm of fringe
zt=.56;pt=lambda x,y,z=zt:a.px([x,y,z]);sq=np.float32([(765,1031),(1948,1029),(2200,1268),(478,1243)]);dq=np.float32([pt(-1.535,18.42),pt(.135,18.42),pt(.135,19.34),pt(-1.535,19.34)])
TM=P([(765,1031),(1100,1030),(1948,1029),(2070,1120),(2196,1262),(2120,1236),(2060,1232),(1940,1222),(1700,1206),(1672,1192),(1640,1196),(1560,1205),(1200,1207),(1100,1204),(1060,1198),(1030,1203),(760,1211),(700,1222),(560,1226),(540,1232),(484,1242)],0)
h=cv2.getPerspectiveTransform(sq,dq);T=cv2.warpPerspective(n,h,(2720,1530),flags=cv2.INTER_CUBIC);Tm=cv2.GaussianBlur(cv2.warpPerspective(TM,h,(2720,1530)),(0,0),.8)
sh=cv2.GaussianBlur(cv2.warpAffine(Tm,np.float32([[1,0,3],[0,1,8]]),(2720,1530)),(0,0),6)*(1-Tm)*SM;o*=(1-.35*sh)[...,None];o=o*(1-Tm[...,None])+T*Tm[...,None]
# fringe: separate twisted tassels
rg=np.random.default_rng(3)
def cord(p,q,w):
  global o
  p,q=np.float32(p),np.float32(q);L_=np.hypot(*(q-p));d=(q-p)/L_;nn=np.float32([-d[1],d[0]]);dx,dy=X-p[0],Y-p[1];x_0,x_1=int(min(p[0],q[0])-30),int(max(p[0],q[0])+30);y_0,y_1=int(min(p[1],q[1])-30),int(max(p[1],q[1])+30);r=np.s_[y_0:y_1,x_0:x_1];s=dx[r]*d[0]+dy[r]*d[1];t=dx[r]*nn[0]+dy[r]*nn[1]+1.5*np.sin(s/L_*3+p[0]);hw=w/2*np.where(s<w*.9,1.25,np.where(s>L_*.78,.8+.7*(s/L_-.78)/.22,.85));al=np.clip(hw-np.abs(t)+.5,0,1)*(s>-2)*np.clip(L_-s,0,1)
  tw=.5+.5*np.sin((s*1.0+t*1.3)*2*np.pi/(w*.95));tuft=s>L_*.78;v=np.where(tuft,.82+.14*np.sin(t*2.6),.70+.28*tw)*(1-.25*(np.abs(t)/hw)**2);col=np.float32((196,212,224))*v[...,None]
  s2=cv2.GaussianBlur(al,(0,0),2.5);o[r]*=(1-.35*np.roll(s2,(3,2),(0,1))*(1-al))[...,None];o[r]=o[r]*(1-al[...,None])+col*al[...,None]
for side,(xe,dr) in {'L':(-1.535,-1),'R':(.135,1)}.items():
  for y in np.linspace(18.46,19.31,12):
    j=rg.uniform(-.012,.012);yy=y;p=pt(xe-dr*.004,yy);q=a.px([xe+dr*(.095+j*.6),yy+.012+j,.56-.022]);cord(p,q,a.ppm([xe,yy,zt])*.0095)
cv2.imwrite(S+'b1in.png',o.clip(0,255).astype(np.uint8));cv2.imwrite(S+'v2.jpg',o[930:].clip(0,255).astype(np.uint8),[1,92]);cv2.imwrite(S+'v.png',cv2.resize(w1[120:960,0:560].clip(0,255).astype(np.uint8),None,fx=2,fy=2))
