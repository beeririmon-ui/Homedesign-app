from m0b import *
def move():
  G=rd('p2.png').astype(np.float32);A=G.copy();cx=2644
  # wipe basket and pouf: left part from the start picture, right part the wall above mirrored down with a soft shade
  y0,y1=1000,1272;yy,xx=np.mgrid[0:H,0:W].astype(np.float32);F2=A.copy();F2[y0:y1,2366:2720]=G[y0-(y1-y0):y0,2366:2720][::-1]
  sh=1-.22*np.clip((yy-1010)/200,0,1)*np.clip((2700-xx)/250,0,1);F2[y0:y1]*=sh[y0:y1,:,None]
  o=a.astype(np.float32);gn=G[1000:1100,2240:2320].mean((0,1))/o[1000:1100,2240:2320].mean((0,1));l=np.clip((2425-xx)/40,0,1)[...,None];o=o*gn;o[:,2362:]=F2[:,2362:]*.98
  F2=np.where((xx>2205)[...,None],F2*(1-np.clip((2375-xx)/14,0,1)[...,None])+o*np.clip((2375-xx)/14,0,1)[...,None],F2)
  m=np.zeros((H,W),np.float32);m[y0:y1+60,2210:2720]=1;m=cv2.GaussianBlur(m,(0,0),7);fy=lambda x:1268+(np.maximum(x,cx)-cx)*.476
  w=(yy<fy(xx))&(yy<y1)|((xx<2375)&(yy<1330)&(yy>990))
  A=np.where((w&(yy>=y0-20))[...,None],A*(1-m[...,None])+F2*m[...,None],A)
  # floor strip under the old basket
  f=(yy>=fy(xx))&(yy<1420)&(xx>2440);tile=G[1440:1530,2660:2720].mean((0,1));A[f]=np.float32(tile)*(.72+.2*(yy[f][:,None]-1268)/150)
  # basket, right half mirrored, 1.13 larger, centre at plan (1.53, 18.17)
  p=np.int32([(676,176),(740,184),(752,176),(772,152),(792,152),(782,172),(764,196),(768,222),(782,276),(772,300),(770,345),(757,366),(720,374),(676,376)])+[1900,900]
  q=np.zeros((H,W),np.uint8);cv2.fillPoly(q,[p],255);q=cv2.erode(q,np.ones((3,3)));c=2576;s=1.13;X=P('mb0',(1.53,18.17,0))[0]
  A=put(A,G,q.astype(np.float32)/255,np.float32([[-s,0,X+s*c],[0,s,1396-s*1274],[0,0,1]]),np.float32([.95,.95,.95]))
  # soft contact shade, then the pouf 1.139 larger at plan (.70, 18.68)
  s=1.139;p=np.int32([(330,322),(336,302),(348,293),(470,284),(560,283),(612,288),(728,331),(742,346),(745,440),(742,518),(734,531),(620,540),(480,549),(400,480)])+[1900,900]
  q=np.zeros((H,W),np.uint8);cv2.fillPoly(q,[p],255);q=cv2.GaussianBlur(q,(0,0),1);M=np.float32([[s,0,2431-s*2414],[0,s,1507-s*1409],[0,0,1]])
  sh=cv2.GaussianBlur(cv2.warpPerspective(q,np.float32([[1,0,14],[0,1,8],[0,0,1]])@M,(W,H)).astype(np.float32)/255,(0,0),12);fl=(yy>=fy(xx));A*=1-(sh*fl*.45)[...,None]
  A=put(A,G,q.astype(np.float32)/255,M,np.float32([1,1,1]))
  bed=np.zeros((H,W),np.uint8);cv2.fillPoly(bed,[np.int32([(2100,1000),(2100,1095),(2160,1142),(2225,1222),(2298,1322),(2335,1350),(2372,1402),(2402,1460),(2430,1530),(2100,1530)])],255);b_=cv2.GaussianBlur(bed,(0,0),1.2).astype(np.float32)[...,None]/255;A=A*(1-b_)+a*b_
  # dark band on the wall behind the lamp shade
  L=cv2.GaussianBlur(A,(0,0),18).mean(2);y0,y1=360,760;t=np.clip((yy-y0)/(y1-y0),0,1);want=L[y0]*(1-t)+L[y1]*t;k=np.clip(want/L,1,1.35);z=np.zeros((H,W),np.float32);z[y0:y1,2505:]=1;z=cv2.GaussianBlur(z,(0,0),14);A*=(1+(k-1)*z)[...,None]
  # cushion corner left over under the duvet fold: checked by eye
  cv2.imwrite(S+'p3.png',A.clip(0,255).astype(np.uint8));print('basket x',X)
if __name__=='__main__': move()
