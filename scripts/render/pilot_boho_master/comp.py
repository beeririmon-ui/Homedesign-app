"""Compose today's site picture of a frame from its manifest (defaults): shadow multiply, layer over, light screen x (1-all alphas)."""
import json,sys,cv2,numpy as np
R='/home/user/homedesign-app/'
def comp(m):
    d=json.load(open(R+m));W,H=d['canvas'];rd=lambda p,f=-1:cv2.imread(R+p,f)
    im=cv2.resize(rd(d['plate'],1),(W,H),interpolation=3).astype(np.float32)/255;cov=np.ones((H,W,1),np.float32)
    for l in d['layers']:
        s=rd(l['shadow']).astype(np.float32)/255
        if s.ndim==2:s=s[...,None]
        if s.shape[2]==4:s=s[...,:3]*s[...,3:]+1-s[...,3:]
        im=im*s[...,:3];a=rd(l['layer']).astype(np.float32)/255;im=im*(1-a[...,3:])+a[...,:3]*a[...,3:];cov*=1-a[...,3:]
    for l in d['light']:
        g=rd(l['file']).astype(np.float32)/255
        g=g[...,:3]*g[...,3:] if g.shape[2]==4 else g
        g=g*cov;im=1-(1-im)*(1-g)
    return (im.clip(0,1)*255+.5).astype(np.uint8)
if __name__=='__main__': cv2.imwrite(sys.argv[2],comp(sys.argv[1]))
