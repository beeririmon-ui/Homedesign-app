"""R1-R4 of the re-check of mb0--v2: code only, $0 -> p8.png"""
from go import *
O=R+'assets/renders/room-real-med-master-2027-01-01/';src0=cv2.imread(O+'mb0--v2.png');o=src0.astype(np.float32);m=cv2.imread(O+'mb1--v2.png');Y,X=np.mgrid[:1530,:2720].astype(np.float32);GB=lambda i,s:cv2.GaussianBlur(i,(0,0),s);lab=lambda i:cv2.cvtColor((i/255).clip(0,1).astype(np.float32),cv2.COLOR_BGR2LAB);ss=lambda a,b,x:np.clip((x-a)/(b-a),0,1)
def P(q,f=0):
  z=np.zeros((1530,2720),np.uint8);cv2.fillPoly(z,[np.int32(q)],255);z=z.astype(np.float32)/255;return GB(z,f) if f else z
SIL=eval(open(S+'93.py').read().split("SIL=")[1].split('\n')[0])
# front edge of the towel, read on a x4 crop
e1=[(0,316),(80,297),(180,262),(240,250),(250,262),(500,262),(640,250),(720,238),(860,220),(980,200),(1080,187),(1160,190),(1260,196),(1400,200),(1600,195)];e2=[(0,190),(150,178),(400,172),(560,158),(660,146),(730,140),(800,152),(860,160),(1080,162),(1600,162),(1700,166)];e3=[(0,164),(170,156),(400,152),(700,148),(950,142),(1150,134),(1250,116),(1340,100),(1430,93),(1500,100),(1580,118),(1680,128)];e4=[(0,134),(250,140),(480,146),(600,160),(700,178),(800,205),(1200,226),(1500,240),(1600,252),(1700,275)]
pts=np.array([(x0+x/4,1140+y/4) for x0,e in((500,e1),(930,e2),(1360,e3),(1790,e4)) for x,y in e]);E=np.interp(np.arange(2720),pts[:,0],pts[:,1]).astype(np.float32);E=GB(E[None],1.2)[0]
# R3
d=Y-E[None];c=E[None]+29;k=ss(-.4,.8,d)*(1-ss(14,29,d))*ss(566,590,X)*(1-ss(1930,1985,X));yr=Y+27;xs=X+27*(.12+.6*ss(1560,1720,X)*(1-ss(1850,1900,X))+.3*ss(1850,1900,X));f=cv2.remap(o,xs.astype(np.float32),yr.astype(np.float32),cv2.INTER_LINEAR);o=o*(1-k[...,None])+f*k[...,None]
sh=(1-.50*np.exp(-np.clip(d,0,None)/2.6)-.14*np.exp(-np.clip(d,0,None)/9));kk=ss(-.4,.8,d)*(d<40)*ss(566,590,X)*(1-ss(1930,1985,X));o*=(1-(1-sh)*kk)[...,None]
# R1
TW=P([(778,1028),(1940,1028),(2040,1080),(2130,1150),(2215,1205)]+[(x,E[x]+1) for x in range(2200,499,-20)]+[(560,1172),(650,1110)],1)
A=lab(o);a=GB(A[...,1],.7)
def stats(A,msk,nm):
  p=A[msk];r=p[:,1]>np.percentile(p[:,1],72);l=p[:,1]<np.percentile(p[:,1],28);s=dict(cream=np.median(p[l],0).round(1).tolist(),red=np.median(p[r],0).round(1).tolist());print(nm,s);return s
bx=[(700,1080,820,1160),(1000,1070,1200,1160),(1400,1080,1600,1160),(1750,1060,1850,1120),(1950,1130,2080,1180)];M=lab(m.astype(np.float32))
for q in [(700,940,800,970),(900,930,1050,990),(1150,980,1300,1060),(1380,1000,1500,1060)]: stats(M,np.s_[q[1]:q[3],q[0]:q[2]],'MB1 '+str(q)) if 0 else stats(M[q[1]:q[3],q[0]:q[2]].reshape(-1,3),slice(None),'MB1 '+str(q))
for q in bx: stats(A[q[1]:q[3],q[0]:q[2]].reshape(-1,3),slice(None),'before '+str(q))
print('tassels',np.median(A[1110:1180,480:560].reshape(-1,3),0),np.median(M[1150:1200,1250:1330].reshape(-1,3),0))
inn=(TW>.9);a2=np.where(inn,a,99.);c=-cv2.dilate(-a2.astype(np.float32),np.ones((25,45)));c=GB(np.where(inn,c,0).astype(np.float32),18)/(GB(inn.astype(np.float32),18)+1e-3)
TR=float(globals().get('TGT',4.2));off=np.clip(c+.9-TR,0,12);w=ss(3,13,a-c);da=(off*(1-w)+np.minimum(off,4.2)*w)*TW;A[...,1]-=da
for q in bx: stats(A[q[1]:q[3],q[0]:q[2]].reshape(-1,3),slice(None),'after '+str(q))
o=cv2.cvtColor(A,cv2.COLOR_LAB2BGR)*255 if 1 else o
# R2 curtain foot: its own weave and folds from above, mirrored, same light
y0=1076.;yr=np.where(Y>y0,2*y0-Y,Y);xr=X+.03*(Y-yr);L=lab(src0.astype(np.float32));g=cv2.remap(src0.astype(np.float32),xr.astype(np.float32),yr.astype(np.float32),cv2.INTER_LINEAR);ro=src0[1058:1078,372:496].astype(np.float32).mean((0,1))
rowm=GB(g[:,372:470].mean(1,keepdims=True),6);g=g*(ro/np.maximum(rowm,1));sl=P(SIL,1.1)
lf=np.interp(Y,[920,1078,1255],[372.5,368.5,364.]);k=ss(1078,1092,Y)*ss(lf-1,lf+2,X)*(1-ss(497,501,X))*(1-sl)*(Y<1262);k=k*(1-P([(300,1236),(372,1236),(372,1280),(300,1280)],1));o=o*(1-k[...,None])+g*k[...,None]
# R4
Lg=lab(o);hz=P([(500,972),(552,972),(552,990),(534,999),(514,1010),(508,1030),(500,1030)],.8)
# back edge of the table: curtain above the line (508,1009)-(549,984), table top below
g2=np.roll(src0.astype(np.float32),58,0);ln=1010-(X-512)*.48;up=hz*(1-ss(-1,1,Y-ln));dn=P([(504,984),(552,976),(552,1006),(504,1016)],1)*ss(-1,1,Y-ln)*(1-ss(6,10,Y-ln));tt=src0[1000:1012,560:600].astype(np.float32).mean((0,1))
o=o*(1-up[...,None])+g2*np.clip(src0[950:965,505:545].mean((0,1))/src0[910:925,505:545].mean((0,1)),.8,1.2)*up[...,None];
pb=P([(773,958),(790,950),(814,950),(812,972),(800,978),(786,990),(773,992)],2)
sf=src0.astype(np.float32);lc=GB(sf[:,760:768].mean(1,keepdims=True),2);lc[956:]=lc[956];tp=GB(sf[940:946].mean(0,keepdims=True),3);wall=lc+(tp-tp[:,764:765])*(1-np.clip((Y-944)/44,0,1))[...,None];tl=sf[986:992,748:760].mean((0,1));bl=ss(977,983,Y)[...,None];fill=wall*(1-bl)+tl*bl
LA=lab(sf);tr=((LA[...,1]>11)&(LA[...,0]<42)&(X<776)).astype(np.float32);pb*=1-GB(cv2.dilate(tr,np.ones((3,3))),.7);duv=((LA[...,0]>62)&(X>786)&(Y>966-(X-786)*.45)).astype(np.float32);o=o*(1-pb[...,None])+fill*pb[...,None]
o=o.clip(0,255).round().astype(np.uint8);df=np.abs(o.astype(int)-src0).max(2);al=np.zeros(df.shape,np.uint8)
for q in[(495,1020,2225,1240),(355,1070,505,1270),(495,960,560,1035),(760,938,830,1000)]: al[q[1]:q[3],q[0]:q[2]]=1
o[al==0]=src0[al==0];cv2.imwrite(S+'p8.png',o);im=lambda q,s:cv2.resize(o[q[1]:q[3],q[0]:q[2]],s,interpolation=3)
cv2.imwrite(S+'v.png',np.vstack([np.hstack([im([340,920,640,1270],(900,1050)),np.vstack([np.hstack([im([490,930,610,1030],(312,260)),im([720,920,860,1000],(588,260)) ]),im([1700,1010,2240,1260],(900,417)),im([700,1020,1240,1230],(900,373))])]),im([440,1160,1340,1260],(1800,200)),im([1340,1160,2240,1260],(1800,200))]))
