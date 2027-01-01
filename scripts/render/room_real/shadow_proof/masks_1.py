"""MB1 product masks, step 1 of 2 (grabCut from the manifest boxes). Run in a scratch folder; writes masks1.npz there. Step 2 (masks_2.py) reseeds pitcher, jar, left-table vase and sill vase.
After both: the black base rows were cut (shelfR from row 614, nvase 833, pitcher 905, jar 911, sill 765, shelfL 617), shelfL eroded 1 px, and the file copied to collage71/paint-med/shadow/mb1-masks.npz."""
import cv2,numpy as np
R='/home/user/homedesign-app/assets/renders/room-real-med-master-2027-01-01/'
a=cv2.imread(R+'mb1--v2.png');L=cv2.cvtColor(a,cv2.COLOR_BGR2LAB).astype(np.float32)
B=dict(sill=[620,654,712,768],shelfL=[1260,492,1342,616],shelfR=[1576,489,1643,617],nvase=[919,732,974,838],tray=[905,824,1022,849],pitcher=[1793,779,1872,912],jar=[1866,840,1944,914],candles=[1755,900,1902,928])
T=dict(shelfL=5,shelfR=4,nvase=4,pitcher=6,jar=6)
M={}
for k,(x0,y0,x1,y1) in B.items():
  p=16;X0,Y0,X1,Y1=x0-p,y0-p,x1+p,y1+p;c=a[Y0:Y1,X0:X1];bg=np.zeros((1,65));fg=np.zeros((1,65));m=np.zeros(c.shape[:2],np.uint8)
  if k in T:
    l=L[Y0:Y1,X0:X1];ring=np.ones(m.shape,bool);ring[p:-p,p:-p]=0;ring[int(m.shape[0]*.6):]=0;wb=np.median(l[ring][:,2]);wa=np.median(l[ring][:,1])
    d=np.hypot(l[...,2]-wb,l[...,1]-wa);m[:]=cv2.GC_BGD;m[p-3:-p+3,p-3:-p+3]=cv2.GC_PR_BGD;ins=np.zeros(m.shape,bool);ins[p:-p,p:-p]=1
    m[(d>T[k])&ins]=cv2.GC_PR_FGD;m[(cv2.erode(((d>T[k]+3)&ins).astype(np.uint8),np.ones((5,5)))>0)]=cv2.GC_FGD
    cv2.grabCut(c,m,None,bg,fg,6,cv2.GC_INIT_WITH_MASK)
  else: cv2.grabCut(c,m,(p-4,p-4,x1-x0+8,y1-y0+8),bg,fg,8,cv2.GC_INIT_WITH_RECT)
  mm=((m==1)|(m==3)).astype(np.uint8)*255;mm=cv2.morphologyEx(mm,cv2.MORPH_OPEN,np.ones((3,3)))
  n,lab,st,_=cv2.connectedComponentsWithStats(mm)
  if n>1 and k!='candles': mm=(lab==1+st[1:,4].argmax()).astype(np.uint8)*255
  F=np.zeros(a.shape[:2],np.uint8);F[Y0:Y1,X0:X1]=mm;M[k]=F;print(k,int((mm>0).sum()))
np.savez_compressed('masks1.npz',**M)
for n,(x0,y0,x1,y1) in dict(shelf=[1220,460,1700,650],right=[1720,740,1980,950],left=[580,620,1060,880]).items():
  c=a[y0:y1,x0:x1].copy()
  for k,F in M.items():
    cn,_=cv2.findContours(F[y0:y1,x0:x1],cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);cv2.drawContours(c,cn,-1,(0,0,255),1)
  cv2.imwrite('m_'+n+'.jpg',cv2.resize(c,None,fx=3,fy=3,interpolation=cv2.INTER_NEAREST),[1,88])
