import sys;sys.path.insert(0,'/home/user/homedesign-app/scripts/render/room_real/collage')
import med
from geo2 import plane_H
from go import *
sys.argv=['x'];exec(open(S+'93.py').read().split("m=cv2.imread(O+'mb1--v2.png')")[0]);SIL=eval(open(S+'93.py').read().split("SIL=")[1].split('\n')[0])
back(S+'p4.png',[80,890,2640,1530],S+'MB0-bed-edge-2.png',S+'p5.png',[[(x,y) for x,y in SIL]],f=3)
n=cv2.imread(S+'p2.png').astype(np.float32);nb=cv2.imread(S+'b1m.png').astype(np.float32);k=P(SIL,1.4)[...,None];o=nb*(1-k)+cv2.imread(S+'p5.png').astype(np.float32)*k
Y,X=np.mgrid[:1530,:2720].astype(np.float32);ss=lambda a,b,x:np.clip((x-a)/(b-a),0,1);GB=lambda i,s:cv2.GaussianBlur(i,(0,0),s);lab=lambda i:cv2.cvtColor((i/255).clip(0,1).astype(np.float32),cv2.COLOR_BGR2LAB);bgr=lambda A:cv2.cvtColor(A.astype(np.float32),cv2.COLOR_LAB2BGR)*255
# P6 upper right corner of the wall: one texture, one tone
r=np.s_[0:420,1500:2720];hp=o-GB(o,14);pt=hp[0:420,1640:2180];tx=np.hstack([pt[:,::-1],pt]);low=GB(o,45);x0=2180;L0=low[0:420,2120:2160].mean(1,keepdims=True);edge=low[0:420,2690:2719].mean(1,keepdims=True);t=ss(2140,2720,np.arange(x0,2720))[None,:,None];edge=L0*.5+edge*.5;new=L0*(1-t)+edge*t+tx[:,:540];k=(ss(2180,2300,X)*(1-ss(230,400,Y)))[0:420,x0:][...,None];o[0:420,x0:]=o[0:420,x0:]*(1-k)+new*k
# P5 wall and ledge run on behind the leaves
A=lab(o);y0,y1,x0=590,745,2440;src=o[y0:y1,2290:2440];row=GB(o,1)[y0:y1,2410:2440].mean(1,keepdims=True);hp=src-GB(src,10);hw=o[740:895,2290:2440]-GB(o[740:895,2290:2440],10);led=((np.arange(y0,y1)>=652)&(np.arange(y0,y1)<722))[:,None,None];hp=np.where(led,hp,hw);tx=np.tile(np.hstack([hp[:,::-1],hp]),(1,2,1))[:,:2720-x0];new=row+tx*.8;lf=A[y0:y1,x0:,0];green=(A[y0:y1,x0:,2]-A[y0:y1,x0:,1]);leaf=np.maximum(1-ss(40,56,lf),ss(13,20,green)*(1-ss(62,72,lf)));leaf=GB(leaf.astype(np.float32),.7)
k=(1-leaf)*ss(2440,2456,X[y0:y1,x0:])*ss(590,606,Y[y0:y1,x0:])*(1-ss(728,744,Y[y0:y1,x0:]));o[y0:y1,x0:]=o[y0:y1,x0:]*(1-k[...,None])+new*k[...,None]
# P7 light of the lamps on the wall, carried from MB1 by the plane of the wall and of the ledge front
a,b=med.C['MB0'],med.C['MB1'];m=cv2.imread(O+'mb1--v2.png');ML=lab(m.astype(np.float32));ok1=np.ones((1530,2720),np.float32)
for q in [[(1960,425),(2150,425),(2235,585),(1950,585)],[(2078,560),(2106,560),(2106,1260),(2078,1260)],[(1800,385),(1960,385),(1960,470),(1910,560),(1800,565)],[(1570,480),(1720,480),(1720,625),(1570,625)],[(2270,380),(2720,380),(2720,1400),(2290,980)],[(1740,640),(2030,760),(2030,1260),(1700,1260)]]: cv2.fillPoly(ok1,[np.int32(q)],0)
ok0=np.ones((1530,2720),np.float32);Z=np.load(S+'mb0-masks.npz')
for kk in Z.files:
  if kk not in('bed',): ok0*=(cv2.dilate(Z[kk],np.ones((9,9)))<40)
def target(pl,y0,y1,sg):
  H=plane_H(b,a,'y',pl);wl=cv2.warpPerspective(ML,H,(2720,1530));w=cv2.warpPerspective(ok1,H,(2720,1530));w=(w>.98).astype(np.float32);w[:y0]=0;w[y1:]=0;return GB(wl*w[...,None],sg)/(GB(w,sg)[...,None]+1e-3),GB(w,sg)
for pl,y0,y1,sg,box,r0,r1 in[(17.66,420,655,14,(2040,430,2440,655),90,4),(17.86,668,712,10,(1900,664,2440,714),4,4),(17.66,722,900,16,(2225,724,2440,880),4,110)]:
  A=lab(o);T,wt=target(pl,y0,y1,sg);e=ok0.copy();e[:y0]=0;e[y1:]=0;cur=GB(A*e[...,None],sg)/(GB(e,sg)[...,None]+1e-3);d=np.clip(T-cur,[-4,-6,-8],[14,8,18]);g=ss(box[0],box[0]+60,X)*(1-ss(box[2]-60,box[2],X))*ss(box[1]-3,box[1]+r0,Y)*(1-ss(box[3]-r1,box[3]+3,Y))*ss(.02,.15,wt)
  lampm=GB((cv2.dilate(Z['fixed_lamp'],np.ones((3,3)))>90).astype(np.float32),.8);sc=GB((cv2.dilate(Z['bedside_sconces'],np.ones((3,3)))>90).astype(np.float32),.8);tr=GB((Z['fixed_tree']>90).astype(np.float32),.8);g=g*(1-np.maximum(np.maximum(lampm,sc),tr));A+=d*g[...,None];o=bgr(A)
# halo along the lamp pole at the ledge: wall and ledge from 14 px beside it
for y in range(648,735):
  for x0_,x1_,s_ in((2263,2273,-16),(2287,2300,16)): o[y,x0_:x1_]=o[y,x0_+s_:x1_+s_]
# right wall lamp: glow without a cut edge
A=lab(o);
# P8
def even(box,ref,ch=(0,1,2),sg=14,amt=.85):
  x0,y0,x1,y1=box;k=ss(x0-18,x0+10,X)*(1-ss(x1-10,x1+18,X))*ss(y0-18,y0+10,Y)*(1-ss(y1-10,y1+18,Y));rf=np.median(A[ref[1]:ref[3],ref[0]:ref[2]].reshape(-1,3),0)
  for i in ch: A[...,i]+=(rf[i]-GB(A[...,i],sg))*k*amt
even((1535,545,1610,628),(1465,545,1520,628))
k=ss(950,958,X)*(1-ss(1068,1076,X))*ss(938,942,Y)*(1-ss(957,962,Y))*(A[...,2]<7)*(A[...,0]>35);k=GB(k.astype(np.float32),.8);A[...,1]=A[...,1]*(1-k)+1.5*k;A[...,2]=A[...,2]*(1-k)+9*k
# P9 cane in the tone of MB1
c0=np.maximum(P([(2486,1258),(2668,1288),(2674,1350),(2500,1332)]),np.maximum(P([(2519,1164),(2538,1166),(2530,1268),(2512,1264)]),P([(2662,1180),(2684,1182),(2684,1320),(2658,1300)])))*ss(36,46,A[...,0])*ss(9,13,A[...,2]);c0=GB(c0.astype(np.float32),.7);r1=ML[1232:1305,2170:2350].reshape(-1,3);r1=r1[(r1[:,0]>45)&(r1[:,2]>8)];r0=A[1265:1335,2500:2650].reshape(-1,3);r0=r0[(r0[:,0]>45)&(r0[:,2]>8)];print('cane',np.median(r1,0),np.median(r0,0))
for i in(1,2): A[...,i]+=(np.median(r1[:,i])-np.median(r0[:,i]))*c0
o=bgr(A)
# P8 corner of the left table and smear beside the tray
ln=np.zeros((1530,2720),np.uint8);cv2.line(ln,(374,1186),(506,1089),255,15);ln=GB(ln.astype(np.float32)/255,3)[...,None]*(1-P(SIL,1.4)[...,None]);o=o*(1-ln)+GB(o,5)*ln
A=lab(o);e=(ok0>0).astype(np.float32);e[655:]=0;e[:300]=0;k=ss(2040,2090,X)*(1-ss(2230,2290,X))*ss(405,440,Y)*(1-ss(500,560,Y))*e
for i in(1,2): A[...,i]+=(GB(A[...,i]*e,38)/(GB(e,38)+1e-3)-GB(A[...,i]*e,7)/(GB(e,7)+1e-3))*k
# curtain foot: one light
ab=P([(378,1150),(440,1108),(504,1062),(504,1078),(440,1126),(378,1168)]);be=P([(378,1196),(440,1152),(500,1106),(500,1124),(440,1172),(378,1212)]);fz=P([(360,1180),(440,1130),(506,1080),(506,1180),(440,1240),(360,1280)],4)*(1-P(SIL,1.4))*(X<508)
for c0_,c1_ in((376,436),(436,506)):
  q=(X>=c0_)*(X<c1_)
  for i in range(3): A[...,i]+=(np.median(A[...,i][(ab*q)>.5])-np.median(A[...,i][(be*q)>.5]))*fz*(ss(c0_-6,c0_+1,X)*(1-ss(c1_-1,c1_+6,X)) if c0_<400 else ss(c0_-1,c0_+6,X))
o=bgr(A).clip(0,255).astype(np.uint8);z=(P([(510,1142),(532,1142),(532,1158),(510,1158)])*255).astype(np.uint8);o[1100:1200,480:580]=cv2.inpaint(o[1100:1200,480:580],z[1100:1200,480:580],3,cv2.INPAINT_TELEA);cv2.imwrite(S+'p6.png',o);im=lambda q,s:cv2.resize(o[q[1]:q[3],q[0]:q[2]],s,interpolation=3)
cv2.imwrite(S+'v2.jpg',o,[1,93]);cv2.imwrite(S+'v.png',np.vstack([np.hstack([im([2120,0,2720,400],(960,640)),im([2120,440,2720,840],(960,640))]),np.hstack([im([470,930,830,1080],(960,400)),im([340,1080,700,1280],(960,533))[:400]]),np.hstack([im([2440,1060,2720,1400],(960,1166))[:640],im([1180,1020,1780,1420],(960,640))])]))
