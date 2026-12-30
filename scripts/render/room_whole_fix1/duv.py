"""duv.py: the duvet of MB1 to the colour of the card (warm natural linen), as it is in MB0. Hue only: lightness, folds, sun and shade stay."""
import cv2,numpy as np
b=cv2.imread('a0-mb1.png');L=cv2.cvtColor(b.astype(np.float32)/255,cv2.COLOR_BGR2Lab);H,W=b.shape[:2]
m=np.zeros((H,W),np.uint8);cv2.fillPoly(m,[np.int32([(268,1190),(262,1130),(320,1010),(380,960),(520,930),(800,908),(860,880),(960,858),(1060,862),(1180,870),(1430,888),(1500,905),(1640,935),(1705,945),(1712,1090),(1630,1130),(1615,1145),(1460,1200),(1240,1270),(1238,1330),(1160,1455),(1120,1430),(1040,1330),(960,1300),(700,1240),(560,1215),(330,1160),(300,1160)])],255)
g=cv2.GaussianBlur(L,(0,0),2.5);K=lambda n:cv2.getStructuringElement(2,(n,n));x0,y0,x1,y1=240,830,1760,1500
gc=np.full((H,W),cv2.GC_BGD,np.uint8);gc[cv2.dilate(m,K(15))>0]=cv2.GC_PR_BGD;red=g[...,1]>7;gc[(m>0)&~red]=cv2.GC_PR_FGD;gc[(cv2.erode(m,K(41))>0)&~red&(g[...,0]>38)]=cv2.GC_FGD;gc[red|(g[...,0]<17)]=cv2.GC_BGD
c=gc[y0:y1,x0:x1].copy();cv2.grabCut(b[y0:y1,x0:x1].copy(),c,None,np.zeros((1,65)),np.zeros((1,65)),4,cv2.GC_INIT_WITH_MASK)
q=np.isin(c,(1,3)).astype(np.uint8);q=cv2.morphologyEx(q,cv2.MORPH_OPEN,K(7));n,lb,st,_=cv2.connectedComponentsWithStats(q);q=np.isin(lb,[i for i in range(1,n) if st[i,4]>1500]).astype(np.uint8)
m[:]=0;m[y0:y1,x0:x1]=q;cv2.fillPoly(m,[np.int32([(296,1085),(308,1120),(330,1140),(318,1146),(300,1150),(281,1182),(274,1176),(273,1140),(282,1105)])],1);m=(m>0)&(L[...,0]>27);cv2.imwrite('duv-m.png',m.astype(np.uint8)*255)
lo=cv2.GaussianBlur(L,(0,0),4);tb=np.interp(lo[...,0],[30,50,75,90,99],[12,12,8.8,6.8,4]);ta=np.interp(lo[...,0],[30,50,75,95],[4.5,4.4,2.8,1.6])
w=cv2.GaussianBlur(m.astype(np.float32),(0,0),1.3);db=np.clip(tb-lo[...,2],0,None);da=np.clip(ta-lo[...,1],0,None)
L[...,2]+=(db*w).astype(np.float32);L[...,1]+=(da*w).astype(np.float32);o=(cv2.cvtColor(L,cv2.COLOR_Lab2BGR)*255).clip(0,255).round().astype(np.uint8)
cv2.imwrite('a1-mb1.png',o);cv2.imwrite('v.jpg',np.vstack([cv2.merge([m[820:1500,240:1760].astype(np.uint8)*255]*3),o[820:1500,240:1760]]))
