"""plain.py ($0): x-tassel-curtain from our own shot of its sister curtain (same listing, same cloth and tassels): the lace band is taken out and its own plain cloth, mirrored from both sides, goes on"""
import cv2,numpy as np
W=__import__('os').environ.get('W68','/tmp/claude-0/s/413234451779/scratchpad/walls-stills/')
S=1024; im=cv2.imread(W+'st/out/curtain-diamond.png').astype(np.float32); yy,xx=np.mgrid[0:S,0:S].astype(np.float32); o0=np.float32([80,220])
LE=np.float32([(500,50),(430,130),(340,212),(250,290),(230,322),(220,372)])+o0; RI=np.float32([(650,90),(560,190),(500,252),(442,310),(410,350),(396,420)])+o0
du=np.float32([1,.263]); du/=np.linalg.norm(du); dv=np.float32([-.68,.73]); Bi=np.linalg.inv(np.float32([[du[0],dv[0]],[du[1],dv[1]]])); uv=lambda P:(P-LE[0])@Bi.T
u,v=[Bi[i,0]*(xx-LE[0][0])+Bi[i,1]*(yy-LE[0][1]) for i in(0,1)]
def edge(P,mg): q=uv(P); k=np.argsort(q[:,1]); return np.interp(v,q[k,1],q[k,0]).astype(np.float32)+mg
uL,uR=edge(LE,-9),edge(RI,14)
fr=594+(xx-305)*.25; bk=262+(xx-580)*.263
m=(u>uL)&(u<uR)&(yy<fr-3)&(yy>bk-8)
at=lambda img,U:cv2.remap(img,xx-(u-U)*du[0],yy-(u-U)*du[1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
g=lambda s:cv2.GaussianBlur(im,(0,0),s)
inside=((u>uL-2)&(u<uR+2)).astype(np.float32)[...,None]; wgt=cv2.GaussianBlur(1-inside,(0,0),7)[...,None]; smo=cv2.GaussianBlur(im*(1-inside),(0,0),7)/np.maximum(wgt,1e-3); hp=im-smo
t=np.clip((u-uL)/(uR-uL),0,1)[...,None]; low=at(smo,uL-3)*(1-t)+at(smo,uR+3)*t
A,B=at(hp,2*uL-u-3),at(hp,2*uR-u+3); k=np.clip((t-.5)*18+.5,0,1); F=low+A*(1-k)+B*k
al=cv2.GaussianBlur(m.astype(np.float32),(0,0),1.)[...,None]*(yy<fr-1)[...,None]
o=np.clip(im*(1-al)+F*al,0,255).round().astype(np.uint8); cv2.imwrite(W+'st/out/x-tassel-curtain-v3.png',o)
cv2.imwrite(W+'v/t.jpg',cv2.resize(o[230:680,260:860],None,fx=2.6,fy=2.6,interpolation=cv2.INTER_CUBIC))
