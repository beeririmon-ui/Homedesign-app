"""stage 1: the five base fixes + two cheap ones"""
from lib import *
import rw
toL=lambda i:cv2.cvtColor(np.float32(i)/255,cv2.COLOR_BGR2LAB);toB=lambda i:cv2.cvtColor(np.float32(i),cv2.COLOR_LAB2BGR)*255
G=lambda i,s:cv2.GaussianBlur(np.float32(i),(0,0),s)
def poly(p,s=0): m=np.zeros((H,W),np.uint8);cv2.fillPoly(m,[np.int32(p)],255);m=np.float32(m)/255;return G(m,s) if s else m
def mb1():
  b=fr(A+'mb1--v2.png');o=fr(A+'mb1.png')
  # --- blanket mask (GrabCut inside a rough outline)
  y0,y1,x0,x1=900,1460,270,1510;c=b[y0:y1,x0:x1].astype(np.uint8);l=toL(c);chroma=np.hypot(l[...,1],l[...,2])
  # cream = bright and weakly coloured; green cloth = dark, or bright with strong yellow
  green=(l[...,0]<34)|((l[...,2]>27)&(l[...,1]<4));out=poly([(280,1085),(300,1050),(490,925),(600,908),(800,912),(1000,935),(1200,955),(1330,975),(1420,1050),(1460,1200),(1500,1290),(1490,1312),(1380,1330),(1345,1400),(1290,1450),(1240,1410),(1180,1310),(1120,1240),(900,1170),(600,1110),(400,1085)])[y0:y1,x0:x1]
  ed=cv2.dilate(out,np.ones((25,25)))
  g=np.full(c.shape[:2],cv2.GC_BGD,np.uint8);g[ed>0]=cv2.GC_PR_BGD;g[(ed>0)&green]=cv2.GC_PR_FGD;g[(cv2.erode(out,np.ones((41,41)))>0)]=cv2.GC_FGD
  g[(ed>0)&(l[...,0]>50)&(l[...,2]<24)]=cv2.GC_BGD
  cv2.grabCut(c,g,None,np.zeros((1,65)),np.zeros((1,65)),4,cv2.GC_INIT_WITH_MASK);k=np.float32((g==1)|(g==3));k=k*(ed>0)
  M=np.zeros((H,W),np.float32);M[y0:y1,x0:x1]=k;wr('blanket-mask.png',M*255)
  # --- corner redraw under the old blanket
  bx=(700,936,1756,1530);e=np.zeros_like(b);e[bx[1]:bx[3],bx[0]:bx[2]]=cv2.resize(rd('mb1-corner-1.png'),(bx[2]-bx[0],bx[3]-bx[1]),interpolation=cv2.INTER_AREA)
  ex=poly([(1000,1240),(1130,1180),(1250,1040),(1420,1240),(1500,1310),(1480,1530),(1040,1530),(1040,1420)])>0;ex|=M>0
  e2=rw.fit(b,e,bx,ex=cv2.dilate(np.uint8(ex),np.ones((9,9)))>0,m=0,verbose='corner');E=b.copy();E[bx[1]:bx[3],bx[0]:bx[2]]=e2
  # old bed leg column red -> headboard brown, in both
  R=poly([(1052,1360),(1052,1382),(1078,1425),(1078,1535),(1500,1535),(1470,1440),(1440,1375),(1396,1330),(1330,1300),(1240,1250),(1100,1270),(1066,1330)],3)[...,None]
  n=b*(1-R)+E*R;l=toL(n);leg=poly([(1060,1400),(1190,1440),(1190,1535),(1040,1535)],8)*np.clip((l[...,1]-6)/6,0,1)*np.clip((30-l[...,0])/8,0,1);l[...,1]-=leg*(l[...,1]-7)*.85;l[...,2]+=leg*(9-l[...,2])*.6;n=toB(l)
  # old blanket on top: matte of the fringe from its darkness against the cream
  lo=toL(b)[...,0];near=cv2.dilate(M,np.ones((9,9)));Lb=G(cv2.dilate(np.where(M>0,0,lo),np.ones((41,41))),9);q=G(lo,.5)/np.maximum(Lb,1)
  k=poly([(1105,1170),(1115,1235),(1160,1320),(1215,1425),(1290,1480),(1360,1430),(1395,1350),(1520,1335),(1520,1200),(1300,1100)],5)
  al=np.maximum(G(cv2.erode(M,np.ones((5,5))),.8),near*np.clip((.68-q)/.3,0,1));al=(al*(k>.02)*np.clip(k*2,0,1))[...,None];sd=np.clip(q+.12,.6,1)*near+(1-near);sd=(1-(1-G(sd,2))*k)[...,None]
  nn=n*sd*(1-al)+b*al;n=np.where(R>0,nn,n);wr('s1-corner.png',n)
  # --- blanket colour
  l=toL(n);m=G(M,1.2);sh=np.clip((34-G(l[...,0],6))/16,0,1)   # 1 in shade
  hue=np.degrees(np.arctan2(l[...,2],l[...,1]));w=M>0;print('shade before',l[w&(sh>.8)].mean(0),'sun',l[w&(sh<.1)].mean(0))
  ch=np.hypot(l[...,1],l[...,2]);da=-(4.8*sh+4.6*(1-sh))*np.clip(ch/6,0,1.25)
  l[...,1]+=da*m;l[...,2]+=(2.2*sh)*m*np.clip(ch/6,0,1);l[...,0]+=(3.8*sh*np.clip(l[...,0]/9,0,1))*m
  print('shade after',l[w&(sh>.8)].mean(0),'sun',l[w&(sh<.1)].mean(0));n=toB(l)
  # --- sill vase edge from mb1.png
  x,y,X,Y=430,600,600,830;c=o[y:Y,x:X];z=4;C=cv2.resize(c,None,fx=z,fy=z,interpolation=cv2.INTER_CUBIC).clip(0,255).astype(np.uint8)
  g=np.full(C.shape[:2],cv2.GC_BGD,np.uint8);cv2.fillPoly(g,[np.int32([(240,155),(425,155),(445,240),(492,350),(470,520),(436,735),(200,735),(185,560),(150,380),(160,310),(215,240)])],cv2.GC_PR_FGD);cv2.fillPoly(g,[np.int32([(262,180),(405,180),(425,260),(465,350),(450,480),(415,700),(222,700),(200,520),(180,380),(190,310),(240,250)])],cv2.GC_FGD)
  cv2.grabCut(C,g,None,np.zeros((1,65)),np.zeros((1,65)),5,cv2.GC_INIT_WITH_MASK);k=np.uint8((g==1)|(g==3));k=cv2.morphologyEx(k,cv2.MORPH_OPEN,np.ones((9,9)));k=np.uint8(G(k,5)>.5)
  br=toL(C);inn=cv2.erode(k,cv2.getStructuringElement(2,(17,17)));inn[700:]=cv2.erode(k,np.ones((1,9)))[700:]
  a=cv2.resize(G(inn,3.2),(X-x,Y-y),interpolation=cv2.INTER_AREA)[...,None];hole=cv2.resize(cv2.dilate(k,np.ones((33,33))),(X-x,Y-y),interpolation=cv2.INTER_NEAREST)
  bg=n[y:Y,x:X].clip(0,255).astype(np.uint8);yb=int(714/z);hole[yb:]=0
  # behind the edge: rows are extended outwards-in, so window bars stay straight
  B=bg.astype(np.float32).copy()
  for r in range(hole.shape[0]):
    q=np.where(hole[r])[0]
    if len(q): L0,R0=q[0]-1,q[-1]+1;mid=(L0+R0)//2;B[r,L0:mid]=B[r,L0-3:L0].mean(0);B[r,mid:R0+1]=B[r,R0+1:R0+4].mean(0)
  top=np.where(hole.any(1))[0][0]
  for cx in range(hole.shape[1]):   # above the rim: from the row over it
    q=np.where(hole[:,cx])[0]
    if len(q) and q[0]<60: B[q[0]:58,cx]=bg[max(0,q[0]-2),cx]
  bad=0;rim=cv2.dilate(k,np.ones((29,29)));reg=G(cv2.resize(rim,(X-x,Y-y),interpolation=cv2.INTER_NEAREST)*(hole>0),1.)[...,None]
  t=(c[60:170,55:100].mean((0,1))+1)/(bg[60:170,55:100].astype(np.float32).mean((0,1))+1)
  s=bg*(1-reg)+B*reg;n[y:Y,x:X]=s*(1-a)+(c/t)*a
  # --- orange crack in the room corner (nice-to-have)
  for r in range(60,470):
    p=n[r,2612:2620].mean(0);q=n[r,2648:2656].mean(0);t=np.linspace(0,1,28)[:,None];f=np.minimum(np.minimum(r-60,470-r)/40,1);old=n[r,2620:2648].copy();lo_=cv2.GaussianBlur(old,(1,9),2.5);n[r,2620:2648]=old*(1-f)+f*(p*(1-t)+q*t+np.random.default_rng(r).normal(0,1.2,(28,1)))
  n[633:641,494:530]=(n[631:633,494:530].mean(0)+n[633:641,533:535].mean(1)[:,None])/2
  wr('v3-mb1.png',n)
def mb0():
  n=fr(A+'mb0--v2.png')
  # --- pouf front
  F=poly([(2349,1343),(2590,1332),(2682,1322),(2694,1345),(2695,1480),(2693,1530),(2425,1530),(2395,1440),(2349,1372)],1.5);l=toL(n);seam=np.clip((l[...,0]-38)/10,0,1)*np.clip((14-np.abs(l[...,1]-6))/8,0,1);m=F*(1-seam)
  gy,gx=np.mgrid[0:H,0:W].astype(np.float32);f=1-np.clip((gy-1335)/215,0,1)*.45
  lum=l[...,0].copy();up=9.5*f*np.clip((26-G(lum,3))/12,0,1.1);l[...,0]+=up*m
  c=np.hypot(l[...,1],l[...,2]);C=np.maximum(c,1)*(1.0+.55*np.clip((26-c)/12,0,1));h=np.arctan2(l[...,2],l[...,1]);h2=h+(np.radians(51)-h)*.85*np.clip((np.radians(56)-h)/.1,0,1)
  l[...,1]=l[...,1]*(1-m)+C*np.cos(h2)*m;l[...,2]=l[...,2]*(1-m)+C*np.sin(h2)*m;q=toL(n)
  r=(F>.9)&(seam<.1);print('pouf',q[r].mean(0),'->',l[r].mean(0),'hue',np.degrees(np.arctan2(l[r][:,2].mean(),l[r][:,1].mean())));n=toB(l)
  # pale outline at its right edge: take the leather just inside
  for y in range(1345,1530):
    row=n[y];ed=2694 if y<1470 else 2694-int((y-1470)*.05)
    lr=row[2670:2712].mean(1);j=2670+int(np.argmax(lr[14:32]))+14
    a=row[j-7:j-4].mean(0);b=row[j+4:j+7].mean(0)
    if row[j].mean()>max(a.mean(),b.mean())+3:
      t=np.clip((np.arange(-3,4)+1.5)/3,0,1)[:,None];row[j-3:j+4]=a*(1-t)+b*t
  # --- lamp pole: one wood tone
  P=np.zeros((H,W),np.float32);P[575:1248,2336:2356]=1;P=G(P,1.);l=toL(n);ys=np.arange(H,dtype=np.float32)
  prof=np.array([l[y,2339:2354].mean(0) for y in range(575,1248)]);yy=np.arange(575,1248);sm=np.array([np.interp(yy,yy,cv2.GaussianBlur(prof[:,k:k+1],(1,0) if 0 else (1,61),12)[:,0]) for k in range(3)]).T
  want=np.stack([np.interp(yy,[575,640,720,860,1000,1060,1120,1248],v) for v in([57,54,51,50,49,44,37,32],[24,19,16,14.5,14,14,14,14.5],[38,30,24,20.5,19.5,19.5,18.5,18])],1)
  prof2=cv2.GaussianBlur(prof,(1,9),2.0)
  l[575:1248]+=(want-prof2)[:,None]*P[575:1248,:,None];n=toB(l)
  # plate shadow: soften its scalloped rim
  m=np.zeros((H,W),np.float32);cv2.ellipse(m,(1376,444),(119,119),0,-62,62,1,20);m=G(m*(np.hypot(gx-1358,gy-445)>117),2.5)[...,None];n=n*(1-m)+G(n,4.5)*m
  wr('v3-mb0.png',n)
if __name__=='__main__': [globals()[k]() for k in (sys.argv[1:] or ['mb0','mb1'])]
