"""h0throw.py: the H0 bench throws cut to the throw only (their cut carried the old glossy cushion), so they sit on the
retaken matte cushion d-bench-cushion-r. The old cushion composite (plate + the QA'd d-bench-cushion) is the 'below' the
throws were cut against; a colour class + GrabCut on the layer's own pixels keeps the throw; the shadow kept to 25 px."""
import sys, os, json, cv2, numpy as np
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
SCR = os.environ['HD_SCRATCH']  # the FB128 scratch (images stay out of the repo)
import wheel_fb128 as W
from g1mask import throw_mask
c=W.load_cfg(f'{SCR}/fb128/H0/cfg.json')
plate=W.canvas_of(c,c['plate'])
d0=W.sdir(c,'d-bench-cushion')
Lc=cv2.imread(d0+'/qa1/layer.png',-1); Sc=cv2.imread(d0+'/qa1/shadow.png',-1)
U=W.compose(plate,[(Lc,Sc)])
rec={}
for s in ('d-bench-throw','v-bench-throw-3'):
    m,inf=throw_mask(c,s,U=U,wl=float(os.environ.get('WL','0.6')))
    d=W.sdir(c,s); L=cv2.imread(d+'/qa1/layer.png',-1).copy(); S=cv2.imread(d+'/qa1/shadow.png',-1).copy()
    soft=np.clip(cv2.GaussianBlur(cv2.dilate(m,np.ones((3,3),np.uint8)).astype(np.float32),(0,0),1.0),0,1)
    a0=L[...,3].astype(np.float32); L[...,3]=np.clip(a0*soft+0.5,0,255).astype(np.uint8)
    dist=cv2.distanceTransform(1-m,cv2.DIST_L2,5); fade=np.clip(1-(dist-12)/13,0,1)
    S=np.clip(255-(255-S.astype(np.float32))*fade+0.5,0,255).astype(np.uint8)
    cv2.imwrite(d+'/layer.png',L); cv2.imwrite(d+'/shadow.png',S)
    rec[s]=dict(alpha_px_before=int((a0>0).sum()),alpha_px_after=int((L[...,3]>0).sum()),mask=inf)
json.dump(rec,open(f'{SCR}/fb128/H0/h0throw.json','w'),indent=1); print(rec)
