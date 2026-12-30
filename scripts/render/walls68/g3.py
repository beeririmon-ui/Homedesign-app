import cv2,numpy as np
from g2 import fringe
N=1024; BG=(0x8B,0x8A,0x88)
# the skirt plate: 13 wide hollows between ridges, a wavy outline, tick lines only at the edge
S=2; n=N*S; yy,xx=np.mgrid[0:n,0:n]; dx,dy=(xx-n/2)/(400*S),(yy-n/2)/(400*S); r=np.hypot(dx,dy); t=np.arctan2(dy,dx)
q=(t/(2*np.pi)*13)%1; w=np.abs(np.sin(np.pi*q))**.75           # 0 on a ridge, 1 in the hollow
out=1.0-.055*w; k=np.clip((r-.60)/(out-.60),0,1)
hgt=-w*k*(.30+.70*k)*.10+.16*k**1.5                          # hollows deepen to the edge, the rim rises
gx=np.gradient(cv2.GaussianBlur(hgt.astype(np.float32),(0,0),5),axis=1)*400*S; gy=np.gradient(cv2.GaussianBlur(hgt.astype(np.float32),(0,0),5),axis=0)*400*S
sh=np.clip(.80+.55*(gx*.7+gy*.7),.42,1.08); tick=(k>.90)&(k<.975)&(((t/(2*np.pi)*150)%1)<.38); sh=np.where(tick,sh*.90,sh)
im=np.where((r<out)[...,None],np.float32([226,212,176])*sh[...,None],np.float32(BG)); im[(r<out)&(r>out-.012)]=np.float32([240,230,202])
im=cv2.resize(im.astype(np.float32),(N,N),interpolation=cv2.INTER_AREA)
for a in(-75,190,110,15): a=np.radians(a); cv2.circle(im,(int(512+372*np.cos(a)),int(512+372*np.sin(a))),9,(214,198,160),3,cv2.LINE_AA)
cv2.imwrite('guide/B2.png',np.clip(im,0,255).astype(np.uint8)[...,::-1])
# the anchor: tufts, not single straws; two layers with uneven ends
im=np.full((N,N,3),BG,np.float32); c=(512,512); g=np.random.default_rng(9)
def tufts(i0,o0,cnt,rgb,sd):
    g=np.random.default_rng(sd)
    for i in range(cnt):
        a=2*np.pi*(i+g.uniform(-.4,.4))/cnt; e=g.uniform(.88,1.04); v0=g.uniform(.75,1.1)
        for _ in range(26):
            b=a+g.normal(0,.028); d=e*g.uniform(.93,1.03); d0=a+g.normal(0,.05); v=v0*g.uniform(.72,1.14); p=(c[0]+i0[0]*np.cos(d0),c[1]+i0[1]*np.sin(d0)); z=(c[0]+o0[0]*d*np.cos(b),c[1]+o0[1]*d*np.sin(b)); cv2.line(im,tuple(map(int,p)),tuple(map(int,z)),tuple(float(min(255,x*v)) for x in rgb),2,cv2.LINE_AA)
tufts((170,230),(350,430),120,(176,136,84),1); tufts((70,130),(312,376),110,(214,176,120),2)
cv2.ellipse(im,(c,(150,300),0),(150,118,78),-1,cv2.LINE_AA)
for ax,sz,m in(((76,152),15,46),((36,100),12,34)):
    for i in range(m): a=2*np.pi*i/m; cv2.circle(im,(int(c[0]+ax[0]*np.cos(a)),int(c[1]+ax[1]*np.sin(a))),sz//2+1,(242,236,224),-1,cv2.LINE_AA)
cv2.imwrite('guide/M55b.png',np.clip(im,0,255).astype(np.uint8)[...,::-1]); cv2.imwrite('v/g3.jpg',np.hstack([cv2.imread('guide/B2.png'),cv2.imread('guide/M55b.png')]))
