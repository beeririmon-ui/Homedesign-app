"""MB0 start picture: even plaster, the same glow at both lamps as in MB1, lower right wall in the tone of MB1. Input only. -> m0.png"""
from go import *
a=cv2.imread(C71+'med0/base-MB0.png').astype(np.float32)/255;m=cv2.imread(R+'assets/renders/room-real-med-master-2027-01-01/mb1--v2.png').astype(np.float32)/255
A=cv2.cvtColor(a,cv2.COLOR_BGR2LAB);M=cv2.cvtColor(m,cv2.COLOR_BGR2LAB);p=lambda I,x0,y0,x1,y1:np.round(np.median(I[y0:y1,x0:x1].reshape(-1,3),0),1)
print('MB1 wall',dict(mid=p(M,1420,430,1550,560),top=p(M,1300,200,1500,300),lowR=p(M,2130,760,2250,900),lowR2=p(M,2260,1000,2290,1020),glowL=p(M,1045,500,1060,560),glowR=p(M,1910,500,1940,560),farL=p(M,960,250,1000,330)))
print('MB0 wall',dict(mid=p(A,1440,500,1640,620),top=p(A,1300,200,1500,300),lowR=p(A,2230,760,2300,900),lowR2=p(A,2300,1000,2440,1050),lowM=p(A,1870,760,1930,850),peachL=p(A,860,480,930,560),peachR=p(A,2130,450,2220,490)))
Z=np.load(S+'mb0-masks.npz');it=np.max([Z[k] for k in Z.files],0).astype(np.float32)/255
def P(*q,f=0):
  z=np.zeros((1530,2720),np.uint8)
  for v in q: cv2.fillPoly(z,[np.int32(v)],255)
  z=z.astype(np.float32)/255;return cv2.GaussianBlur(z,(0,0),f) if f else z
tab=P([(1850,975),(1900,970),(2130,970),(2190,990),(2216,1010),(2218,1345),(1850,1345)],[(510,1345),(510,1005),(545,990),(615,970),(865,970),(865,1345)],f=1.2)
free=(1-np.clip(it,0,1))*(1-tab);Y,X=np.mgrid[:1530,:2720].astype(np.float32)
# lower wall right of the headboard: tone of MB1
low=P([(1846,718),(2720,718),(2720,1262),(1846,1262)])*cv2.GaussianBlur(P([(1846,718),(2720,718),(2720,1262),(1846,1262)]),(0,0),2)*free
xs=[1846,1880,1960,2120,2300,2720];tL=np.interp(X,xs,[46,54,66,73,74,70]);tL*=np.interp(Y,[718,760,900,1000,1100,1262],[.86,.97,1,.9,.84,.80]);n=cv2.GaussianBlur(low,(0,0),25)+1e-3
for i,t in ((0,tL),(1,-1.),(2,1.6)): lo=cv2.GaussianBlur(A[...,i]*low,(0,0),25)/n;A[...,i]+=(t-lo)*low*(.9 if i==0 else .85)
# upper wall: no old warm patches; then one equal glow behind each lamp, as strong as in MB1
up=P([(572,0),(2720,0),(2720,655),(572,655)],f=6)*free;n=cv2.GaussianBlur(up,(0,0),22)+1e-3
ta=np.interp(Y,[0,250,450,655],[.2,0,-1.6,-2]);tb=np.interp(Y,[0,250,450,655],[5.5,5,1.5,-.4])
for i,t in ((1,ta),(2,tb)):
  lo=cv2.GaussianBlur(A[...,i]*up,(0,0),22)/n;A[...,i]+=(t-lo)*up*.85
lo=cv2.GaussianBlur(A[...,0]*up,(0,0),28)/n if 0 else cv2.GaussianBlur(A[...,0]*up,(0,0),28)/(cv2.GaussianBlur(up,(0,0),28)+1e-3)
for cx in (705,2014):
  w=np.exp(-(((X-cx)/170)**2+((Y-560)/150)**2)*1.2);A[...,0]+=(78-lo)*w*up*.8
  gl=np.exp(-(((X-cx)/92)**2+((Y-585)/78)**2));A[...,1]+=9*gl*up;A[...,2]+=27*gl*up;A[...,0]+=4*gl*up
w=np.exp(-(((X-2284)/210)**2+((Y-600)/150)**2));A[...,2]+=7*w*up;A[...,1]+=1.5*w*up
o=(cv2.cvtColor(A,cv2.COLOR_LAB2BGR)*255).clip(0,255).round().astype(np.uint8);cv2.imwrite(S+'m0.png',o);cv2.imwrite(S+'v2.jpg',o,[1,92])
