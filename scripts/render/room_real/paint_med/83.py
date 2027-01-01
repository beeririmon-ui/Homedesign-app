import sys;sys.path.insert(0,'/home/user/homedesign-app/scripts/render/room_real/collage')
import med
from go import *
o=cv2.imread(S+'n16.png').astype(np.float32);Y,X=np.mgrid[:1530,:2720].astype(np.float32)
def P(q,f): z=np.zeros((1530,2720),np.uint8);cv2.fillPoly(z,[np.int32(q)],255);return cv2.GaussianBlur(z,(0,0),f).astype(np.float32)/255
ss=lambda a,b,x:np.clip((x-a)/(b-a),0,1)
# curtain foot down to the fringe
g=cv2.resize(cv2.imread(S+'MB0-bed-side-1.png'),(948,530),interpolation=cv2.INTER_AREA).astype(np.float32);G=np.zeros_like(o);G[1000:,120:1068]=g;G*=np.median(o[1040:1090,390:440].reshape(-1,3),0)/np.median(G[1040:1090,390:440].reshape(-1,3),0)
k=P([(372,1085),(502,1085),(502,1146),(475,1171),(450,1190),(420,1207),(408,1216),(392,1232),(372,1240)],1.1)[...,None];o=o*(1-k)+G*k
# right lower corner of the duvet: its edge runs on straight
k=(ss(1497,1501,Y)*ss(2300,2320,X)*(1-ss(2470,2490,X)))[...,None];w=o.copy()
for y in range(1497,1530):
  s=np.arange(2720,dtype=np.float32)-(y-1497)*.56;w[y]=cv2.remap(o[1470+((y-1497)%20):1471+((y-1497)%20)],s[None]-0*s,np.zeros((1,2720),np.float32),1)[0] if 0 else cv2.remap(o[1496:1497],s[None],np.zeros((1,2720),np.float32),1)[0]
gr=o[1460:1493]-cv2.GaussianBlur(o[1460:1493],(0,0),3);w[1497:1530]+=gr;o=o*(1-k)+w*k
# dotted seam column on the wall, notch beside the table
for y0,y1,x0,x1 in [(414,712,594,618)]:
  t=((np.arange(x0,x1)-x0)/(x1-x0))[None,:,None];l=cv2.GaussianBlur(o[y0:y1,x0-6:x0].mean(1,keepdims=True),(0,0),2);r=cv2.GaussianBlur(o[y0:y1,x1:x1+6].mean(1,keepdims=True),(0,0),2);f=l*(1-t)+r*t+(o[y0:y1,x1+4:x1+4+x1-x0]-cv2.GaussianBlur(o[y0:y1,x1+4:x1+4+x1-x0],(0,0),3));a=(np.minimum(ss(x0,x0+3,np.arange(x0,x1)),1-ss(x1-3,x1,np.arange(x0,x1)))[None]*np.minimum(ss(y0,y0+8,np.arange(y0,y1)),1-ss(y1-60,y1-48,np.arange(y0,y1)))[:,None])[...,None].astype(np.float32);o[y0:y1,x0:x1]=o[y0:y1,x0:x1]*(1-a)+f*a
t=((np.arange(1111,1127)-1111)/15.)[:,None,None];o[1111:1127,2208:2236]=o[1110:1111,2208:2236]*(1-t)+o[1127:1128,2208:2236]*t
# equal lamp glow, no peach patch on the ledge line, no orange smudge above the floor lamp
A=cv2.cvtColor((o/255).clip(0,1).astype(np.float32),cv2.COLOR_BGR2LAB);lo=[cv2.GaussianBlur(A[...,i],(0,0),8) for i in range(3)]
m=(ss(618,632,Y)*(1-ss(655,662,Y))*ss(1830,1870,X)*(1-ss(2110,2150,X)));m2=(ss(618,632,Y)*(1-ss(655,662,Y))*ss(566,580,X)*(1-ss(860,900,X)));m3=np.exp(-(((X-2200)/60)**2+((Y-466)/16)**2))
for i,t_ in((1,-.5),(2,3.2)):
  A[...,i]+=(t_-lo[i])*(m*.6+m2*.4)
  A[...,i]+=((.4 if i==1 else 5.)-lo[i])*m3*.8
o=cv2.cvtColor(A,cv2.COLOR_LAB2BGR)*255
# contact under both shelf vases: shade, not a black line
for x0,y0,x1,y1,c in [(1236,664,1316,682,672),(1676,664,1742,682,674)]:
  r=np.s_[y0:y1,x0:x1];z=o[r];lu=z.mean(2);tg=86+np.clip(Y[r]-c,0,8)*9;n=np.where(lu<tg,tg-(tg-lu)*.22,lu);q=ss(0,25,tg-lu)*(ss(c-1,c+2,Y[r]) if x0<1400 else ss(y0,y0+4,Y[r]));q=cv2.GaussianBlur(q.astype(np.float32),(0,0),.6)[...,None];o[r]=z*(1-q)+n[...,None]*np.float32([.97,1,1.03])*q
o=o.clip(0,255).round().astype(np.uint8);cv2.imwrite(S+'n17.png',o)
im=lambda b,s:cv2.resize(o[b[1]:b[3],b[0]:b[2]],s,interpolation=3)
cv2.imwrite(S+'v.png',np.vstack([np.hstack([im([340,1040,660,1260],(960,660)),im([2200,1330,2520,1530],(960,600)) if 0 else im([2200,1310,2520,1530],(960,660))]),np.hstack([im([580,400,1060,730],(960,660)),im([1660,400,2300,730],(960,495)) if 0 else im([1820,400,2300,730],(960,660))]),np.hstack([im([1200,500,1360,700],(600,750)),im([1660,500,1820,700],(600,750)),im([2150,1060,2342,1240],(720,750)) ])]))
a_=med.C['MB0'];pm=lambda p:a_.ppm(p)/100
print({'shelf':pm([-.07,17.76,1.1]),'sill':pm([-2.42,18.35,.75]),'table':pm([-1.95,17.84,.56]),'tableR':pm([.42,17.8,.55]),'plates':pm([.4,17.98,.55]),'lamp':pm([-1.875,17.8,1.2]),'holder':pm([1.22,18.2,.2]),'pillow':pm([-.7,17.95,.65])})
