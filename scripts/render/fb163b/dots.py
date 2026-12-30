"""dots.py ($0): the polka dots of the dress at the SKU's size and distance (0.75 cm across, 3 cm apart, staggered): the dots of our own shot are filled with its own cloth, new ones are dyed into the weave"""
import cv2,numpy as np,os
W=os.environ.get('W163','/tmp/claude-0/s/413234451779/scratchpad/fb163b/'); im=cv2.imread(W+'raw/bunny-dress-t3.png'); N=im.shape[0]; L=cv2.cvtColor(np.float32(im)/255,cv2.COLOR_BGR2LAB); k=N/900
P=np.int32(np.array([(378,455),(502,458),(515,560),(540,650),(566,715),(560,728),(430,745),(338,772),(328,730),(352,590)])*k); z=np.zeros((N,N),np.uint8); cv2.fillPoly(z,[P],1)
g=cv2.GaussianBlur(L,(0,0),1.2); yy,xx=np.mgrid[0:N,0:N].astype(np.float32); hue=g[...,1]; loc=cv2.medianBlur(np.uint8(np.clip(hue*4+100,0,255)),51).astype(np.float32)
d=((hue*4+100-loc)>9)&(z>0)&(g[...,2]>8); d[g[...,1]>25]=0
d=cv2.morphologyEx(d.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); n,l,s,_=cv2.connectedComponentsWithStats(d); keep=[i for i in range(1,n) if 30*k*k<s[i,4]<420*k*k and s[i,1]>472*k]; d=np.isin(l,keep).astype(np.uint8); print('dots found',len(keep))
cl=((g[...,2]>10)&(z>0)).astype(np.uint8); cl=cv2.morphologyEx(cl,cv2.MORPH_CLOSE,np.ones((15,15),np.uint8)); n,l,s,_=cv2.connectedComponentsWithStats(cv2.morphologyEx(cl,cv2.MORPH_OPEN,np.ones((9,9),np.uint8))); cl=(l==1+np.argmax(s[1:,4])).astype(np.uint8); inn=cv2.erode(cl,np.ones((15,15),np.uint8))
d=d&cv2.erode(cl,np.ones((3,3),np.uint8)); D=cv2.dilate(d,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))&cl; base=cv2.inpaint(im,D*255,9,cv2.INPAINT_TELEA).astype(np.float32)
hp=im.astype(np.float32)-cv2.GaussianBlur(im.astype(np.float32),(0,0),3); sh=np.roll(hp,(int(13*k),int(9*k)),(0,1)); w=cv2.GaussianBlur(D.astype(np.float32),(0,0),1)[...,None]; bad=np.roll(D|(1-inn),(int(13*k),int(9*k)),(0,1))[...,None]; base=cv2.GaussianBlur(base,(0,0),1)*w+base*(1-w)+sh*w*(1-bad)
core=cv2.erode(d,np.ones((3,3),np.uint8))>0; ring=(D>0)&(cv2.dilate(d,np.ones((3,3),np.uint8))==0); ratio=np.median(im[core],0)/np.median(im[ring],0); print('dye',ratio)
a=np.zeros((N*4,N*4),np.uint8); r=9.6; gx,gy=64,36; row=0
for y in np.arange(486,770,gy):
    for x in np.arange(330,580,gx):
        u=x+(gx/2 if row%2 else 0)+(y-486)*-.06; v=y+(u-440)*.03
        cv2.ellipse(a,((u*k*4,v*k*4),(2*r*k*4*(.8 if u>505 else .95),2*r*k*4),0),255,-1)
    row+=1
a=cv2.resize(a,(N,N),interpolation=cv2.INTER_AREA).astype(np.float32)/255
a*=cv2.GaussianBlur(cv2.erode(cl,np.ones((3,3),np.uint8)).astype(np.float32),(0,0),.8)
a=cv2.GaussianBlur(a,(0,0),.7)[...,None]; o=base*(1-a)+base*ratio*a
cv2.imwrite(W+'raw/bunny-dress-t3d.png',np.clip(o+.5,0,255).astype(np.uint8)); cv2.imwrite(W+'v/dots.jpg',cv2.resize(np.hstack([im,np.clip(o,0,255).astype(np.uint8)])[int(420*k):int(800*k)],None,fx=1.1,fy=1.1))
