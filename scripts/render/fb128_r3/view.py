"""view.py <frame> <out.jpg> <x0,y0,x1,y1> <swap slot=step,...|-> [alpha_of_step] : composite crop (lit), optional alpha overlay"""
import sys, os, cv2, numpy as np
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCR = os.environ['HD_SCRATCH']  # the FB128 scratch (images stay out of the repo)

import wheel_fb128 as W
fr,out,box,sw=sys.argv[1:5]
c=W.load_cfg(f'{SCR}/fb128/{fr}/cfg.json')
for k in sys.argv[6:7]: pass
Q1=[x for x in os.environ.get('QA1','').split(',') if x]
_lay=W.lay
def lay2(c,sid):
    if sid in Q1:
        d=W.sdir(c,sid); return cv2.imread(d+'/qa1/layer.png',-1), cv2.imread(d+'/qa1/shadow.png',-1)
    return _lay(c,sid)
W.lay=lay2
excl=os.environ.get('EXCL','').split(',')
for e in excl:
    if e: c['steps'].pop(e,None)
swap={} if sw=='-' else dict(x.split('=') for x in sw.split(','))
im=W.lit(c,W.all_defaults(c,swap),swap)
x0,y0,x1,y1=map(int,box.split(','))
cr=im[y0:y1,x0:x1]
tiles=[cr]
if len(sys.argv)>5:
    for st in sys.argv[5].split(','):
        L,S=W.lay(c,st); a=L[y0:y1,x0:x1,3:4]/255.
        ov=cr*(1-0.5*a)+np.array([0,0,255])*0.5*a
        s=S[y0:y1,x0:x1,None]/255.; ov2=cr*s
        tiles+= [ov.astype(np.uint8)]
t=np.hstack(tiles) if (x1-x0)*len(tiles)<3000 else np.vstack(tiles)
sc=float(os.environ.get('SC','1'))
if sc!=1: t=cv2.resize(t,None,fx=sc,fy=sc,interpolation=cv2.INTER_LANCZOS4 if sc>1 else cv2.INTER_AREA)
cv2.imwrite(out,t,[cv2.IMWRITE_JPEG_QUALITY,88])
