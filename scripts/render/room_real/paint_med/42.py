from go import *
O=R+'assets/renders/room-real-med-master-2027-01-01/'
back(O+'mb1.png',[1040,640,1760,1045],S+'cushion-1.png',S+'t1.png',[[(1165,775),(1225,738),(1310,748),(1385,735),(1410,742),(1500,752),(1530,790),(1505,893),(1480,902),(1440,922),(1340,912),(1200,892),(1165,880)]],f=8)
a=cv2.imread(S+'t1.png').astype(np.float32);Y,X=np.mgrid[:1530,:2720].astype(np.float32)
ss=lambda e0,e1,x:np.clip((x-e0)/(e1-e0),0,1)
# Q2 old green shade under the left table: table edge runs on, then the linen beside it
b=a.copy()
for y in range(856,861): b[y,1008:1083]=a[853,1008:1083]*(1-.03*(y-855))
for y in range(861,874):
  l=a[y,1000:1006].mean(0);r=a[y,1086:1092].mean(0);t=((np.arange(1006,1086)-1006)/80.)[:,None];g=(a[y+14,1006:1086]-cv2.GaussianBlur(a[y+14][None],(0,0),6)[0,1006:1086])*.6;b[y,1006:1086]=l*(1-t)+r*t+g
b[861,1004:1083]*=.86
k=(ss(1002,1028,X)*(1-ss(1078,1086,X))*ss(853,857,Y)*(1-ss(870,873,Y)))[...,None];a=a*(1-k)+b*k
# Q3 the black line under both shelf vases becomes the shade of the ledge
for x0,y0,x1,y1 in [(1272,611,1342,624),(1578,607,1644,621)]:
  r=np.s_[y0:y1,x0:x1];z=a[r];lu=z.mean(2);tg=(88.+np.clip(Y[r]-(615 if x0<1400 else 611),0,9)*9);n=np.where(lu<tg,tg-(tg-lu)*.2,lu);w=ss(0,4,Y[r]-y0);col=n[...,None]*np.float32([.97,1.0,1.03]);q=(ss(tg,tg-25,lu)*w)
  if x0<1400: q*=ss(613,616,Y[r])
  q=cv2.GaussianBlur(q,(0,0),.6);a[r]=z*(1-q[...,None])+col*q[...,None]
# Q4 the shutter boards run on down beside the window jar
pr=a[694:706,700:741].mean(0);pr[:13]=pr[13:16].mean(0)
top=a[694:706,722:736].mean();z=a[706:751,700:741].copy();n=np.repeat(pr[None],45,0);n+=cv2.resize(a[690:706,713:741]-cv2.GaussianBlur(a[690:706,713:741],(0,0),3),(41,45))*.7
lu=z.mean(2);m=ss(150,196,lu)*(1-ss(40,45,np.arange(45,dtype=np.float32)))[:,None]*ss(0,4,np.arange(45,dtype=np.float32))[:,None]*(1-ss(36,39,np.arange(41,dtype=np.float32)))[None]
yy=np.arange(706,751)[:,None];m*=(yy<748-0.0*yy);a[706:751,700:741]=z*(1-m[...,None])+n*m[...,None]
# Q5 last rows from the collage's own floor, in this tone
f=cv2.imread(S+'s0.png').astype(np.float32);rt=(cv2.GaussianBlur(a[1470:1512],(0,0),20)[30]+2)/(cv2.GaussianBlur(f[1470:1512],(0,0),20)[30]+2);rt=cv2.GaussianBlur(rt[None],(0,0),40);k=ss(1508,1518,Y)[...,None];a=a*(1-k)+f*np.clip(rt,.8,1.2)*k
# Q8 left end of the light patch on the ledge, softer
r=np.s_[600:650,1112:1140];k=(ss(1114,1120,X)*(1-ss(1130,1138,X)))[r][...,None];a[r]=a[r]*(1-k)+cv2.GaussianBlur(a,(0,0),3)[r]*k
o=a.clip(0,255).round().astype(np.uint8);cv2.imwrite(S+'s13.png',o)
f=lambda b,s:cv2.resize(o[b[1]:b[3],b[0]:b[2]],s,interpolation=3)
cv2.imwrite(S+'v.png',np.vstack([np.hstack([f([980,800,1130,890],(1000,600)),f([600,640,760,760],(800,600))]),np.hstack([f([1100,580,1380,650],(1000,250)),f([1540,580,1764,650],(800,250))]),f([0,1410,720,1530],(1800,300)),f([1000,660,1800,1000],(1800,765))]))
