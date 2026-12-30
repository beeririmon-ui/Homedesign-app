"""greyfix.py: the rest of the grey input patch that the model left on the bare plaster beside the right living-room lamp -> the plaster round it."""
import cv2,numpy as np;from specs import S;from ed import rect
j=S['LR3'];x0,y0,x1,y1=j['crop'];s=1024/(x1-x0);G=np.zeros((1024,1024),np.uint8)
for q in j['grey']: cv2.fillPoly(G,[((rect(q)-[x0,y0])*s).astype(np.int32)],1)
i=cv2.imread('t1/LR3-out.png').astype(np.float32);L=cv2.cvtColor(i/255,cv2.COLOR_BGR2Lab);G=cv2.dilate(G,np.ones((13,13),np.uint8))>0
grey=(np.hypot(L[...,1],L[...,2])<7)&(L[...,0]>47)&(L[...,0]<72)&G;lamp=((L[...,2]>14.5)|(L[...,0]<44));lamp[620:]=1
lamp=cv2.morphologyEx(lamp.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8));h=np.zeros((1026,1026),np.uint8);f=lamp.copy();cv2.rectangle(f,(0,0),(1023,619),0,1);cv2.floodFill(f,h,(0,0),1);cap=(f==0)&(np.mgrid[0:1024,0:1024][0]>495);lamp=(lamp>0)|cap
g=cv2.morphologyEx((grey&~lamp).astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3),np.uint8));n,lb,st,_=cv2.connectedComponentsWithStats(g);g=np.isin(lb,[k for k in range(1,n) if st[k,4]>120])
g=(cv2.dilate(g.astype(np.uint8),cv2.getStructuringElement(2,(11,11)))>0)&~lamp;wall=(~cv2.dilate(g.astype(np.uint8),np.ones((5,5),np.uint8)).astype(bool))&(L[...,0]>72)&(L[...,2]<14)
w=cv2.GaussianBlur(wall.astype(np.float32),(0,0),22);F=cv2.GaussianBlur(i*wall[...,None],(0,0),22)/np.maximum(w,1e-4)[...,None]
gr=i[620:1010,560:1000];h=gr-cv2.GaussianBlur(gr,(0,0),6);T=np.tile(np.vstack([np.hstack([h,h[:,::-1]]),np.hstack([h[::-1],h[::-1,::-1]])]),(2,2,1))[:1024,:1024];F+=T
a=np.maximum(cv2.GaussianBlur(g.astype(np.float32),(0,0),1.5)*(~lamp),g).astype(np.float32);a=cv2.GaussianBlur(a,(0,0),.8)[...,None];cv2.imwrite('c/LR3-out.png',(i*(1-a)+F*a).clip(0,255).astype(np.uint8))
