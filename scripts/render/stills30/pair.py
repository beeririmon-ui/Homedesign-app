"""pair.py out src [dx=.] [k=.62] [gap=.04] [back=.05]: two of the same product from our own still: the same picture twice, the shadows multiply"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/413234451779/scratchpad/stills')
from flat import *
def pair(out,src,k=.0,gap=.06,back=.06,fill=.76,wall=False,stack=False):
    o=np.load(S+f'out/{src}.npy').astype(np.float32); m=cv2.imread(S+f'out/{src}-mask.png',0)>127
    ys,xs=np.nonzero(m); w,h=np.ptp(xs),np.ptp(ys); N=1024
    if stack: k=k or min(.72*N/w,.72*N/(h*2+.1*N))
    k=k or min(fill*N/((2+gap*w/w)*w+gap*N),.76*N/(h*(1+back)))
    g=gap*N; cx,cy=(xs.min()+xs.max())/2,(ys.min()+ys.max())/2; up=back*h*k
    R=np.ones_like(o); mo=np.zeros((N,N),bool)
    P=((0,-(h*k+.09*N)/2),(0,(h*k+.09*N)/2)) if stack else ((-(w*k+g)/2,-up/2),((w*k+g)/2,up/2))
    for sx,sy in P:
        M=np.float32([[k,0,N/2+sx-k*cx],[0,k,N/2+sy-k*cy]])
        a=cv2.warpAffine(o-1,M,(N,N),flags=cv2.INTER_AREA)+1; mm=cv2.warpAffine(m.astype(np.uint8)*255,M,(N,N))>127
        # a product in front hides the shadow behind it
        R=np.where(mm[...,None],a,np.where(mo[...,None],R*np.clip(a,0,1) ,R*a)); mo|=mm
    R=tidy(R,mo)
    np.save(S+f'out/{out}.npy',R.astype(np.float16)); save(R,S+f'out/{out}.png'); cv2.imwrite(S+f'out/{out}-mask.png',mo.astype(np.uint8)*255); return check(out)
if __name__=='__main__':
    kw={a.split('=')[0]:float(a.split('=')[1]) for a in sys.argv[3:]}; pair(sys.argv[1],sys.argv[2],**kw)
