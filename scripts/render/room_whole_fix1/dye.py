"""dye.py: the woven plate keeps its place, size, weave and light; only its colour goes to the card's honey straw (#A9824F)."""
import cv2,numpy as np
b=cv2.imread('a0-living.png').astype(np.float32)/255;L=cv2.cvtColor(b,cv2.COLOR_BGR2Lab);x0,y0,x1,y1=2230,550,2480,790;c=L[y0:y1,x0:x1]
u=(b[y0:y1,x0:x1]*255).astype(np.uint8);g=np.full(c.shape[:2],cv2.GC_BGD,np.uint8);yy,xx=np.mgrid[y0:y1,x0:x1];d=np.hypot((xx-2350.5)/94.5,(yy-670)/92.3);g[d<1.06]=cv2.GC_PR_BGD;g[d<1.0]=cv2.GC_PR_FGD;g[d<.93]=cv2.GC_FGD
cv2.grabCut(u,g,None,np.zeros((1,65)),np.zeros((1,65)),4,cv2.GC_INIT_WITH_MASK);m=np.isin(g,(1,3)).astype(np.uint8);m=cv2.morphologyEx(cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)),cv2.MORPH_OPEN,np.ones((9,9),np.uint8))
t=cv2.cvtColor(np.float32([[[0x4F,0x82,0xA9]]])/255,cv2.COLOR_BGR2Lab)[0,0];k=cv2.erode(m,np.ones((7,7),np.uint8))>0;v=np.median(c[k],0);print('now',v.round(1),'card',t.round(1))
m=((d<1.0)).astype(np.uint8)      # the plate is a clean ellipse: its own outline, rim included
D=c[...,0]-v[0];f=52+np.where(D>0,D*.95,D*1.15);f=np.clip(f,16,84);
q=np.clip(f/52,.35,1.2);n=np.dstack([f,(10+(c[...,1]-v[1])*.35)*q**.35,(27+(c[...,2]-v[2])*.5)*q**.7]).astype(np.float32)
halo=0;a=cv2.GaussianBlur(m.astype(np.float32),(0,0),1.2)[...,None];o=b.copy();r=cv2.cvtColor(n.astype(np.float32),cv2.COLOR_Lab2BGR);o[y0:y1,x0:x1]=b[y0:y1,x0:x1]*(1-a)+r*a
q=cv2.cvtColor(o,cv2.COLOR_BGR2Lab);w=np.clip(1-(d-1)/.14,0,1)*(d>1.0);z=q[y0:y1,x0:x1];k=np.clip(z[...,1]-3.5,0,None)*w;z[...,1]-=k*.8   # red spill of the old plate on the plaster round it
o=cv2.cvtColor(q,cv2.COLOR_Lab2BGR);cv2.imwrite('a1-living.png',(o*255).clip(0,255).round().astype(np.uint8))
