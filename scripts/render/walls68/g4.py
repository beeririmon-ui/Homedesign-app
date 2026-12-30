import cv2,numpy as np
from g2 import fringe
N=1024; BG=(0x8B,0x8A,0x88)
# the skirt plate: 13 wide hollows between ridges, a wavy outline, tick lines only at the edge
S=2; n=N*S; yy,xx=np.mgrid[0:n,0:n]; dx,dy=(xx-n/2)/(400*S),(yy-n/2)/(400*S); r=np.hypot(dx,dy); t=np.arctan2(dy,dx)
q=(t/(2*np.pi)*14)%1; w=np.sin(np.pi*q)**2
out=1.0-.028*w; k=np.clip((r-.60)/(out-.60),0,1)
hgt=-w*k*(.30+.70*k)*.075+.16*k**1.5                          # hollows deepen to the edge, the rim rises
gx=np.gradient(cv2.GaussianBlur(hgt.astype(np.float32),(0,0),5),axis=1)*400*S; gy=np.gradient(cv2.GaussianBlur(hgt.astype(np.float32),(0,0),5),axis=0)*400*S
sh=np.clip(.80+.55*(gx*.7+gy*.7),.42,1.08); tick=(k>.90)&(k<.975)&(((t/(2*np.pi)*150)%1)<.38); sh=np.where(tick,sh*.90,sh)
im=np.where((r<out)[...,None],np.float32([226,212,176])*sh[...,None],np.float32(BG)); im[(r<out)&(r>out-.012)]=np.float32([240,230,202])
im=cv2.resize(im.astype(np.float32),(N,N),interpolation=cv2.INTER_AREA)
for a in(-75,190,110,15): a=np.radians(a); cv2.circle(im,(int(512+372*np.cos(a)),int(512+372*np.sin(a))),9,(214,198,160),3,cv2.LINE_AA)
cv2.imwrite('guide/B3.png',np.clip(im,0,255).astype(np.uint8)[...,::-1])
cv2.imwrite('v/g4.png',cv2.imread('guide/B3.png'))
