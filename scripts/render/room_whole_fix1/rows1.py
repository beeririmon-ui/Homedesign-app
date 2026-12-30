"""rows1.py: the 6 mirrored rows at the top and bottom -> rows of the plate, tone matched; where an object crosses the edge
(rod, cord, mat, rug, cloth) the plate has no such pixels: there the object's own lines are continued along their local direction."""
import cv2,numpy as np,sys
from rows0 import P,V
N=6
def edge(a,b,obj,SG=7,N=6):   # top edge of a (a flipped for the bottom); b plate; obj: x ranges continued along own direction, 'auto' adds none
    H,W=a.shape[:2];a=a.astype(np.float32);b=b.astype(np.float32);out=a.copy()
    blk=slice(N,N+14)
    q=lambda im:cv2.GaussianBlur(im[blk].mean(0)[None],(0,0),7)+6
    pl=b[:N+4]*np.clip(q(a)/q(b),.25,4)
    # directional continuation
    g=cv2.GaussianBlur(cv2.cvtColor(a[:N+40].clip(0,255).astype(np.uint8),6).astype(np.float32),(0,0),.8);S=np.arange(-9,9.01,.25);cost=[]
    xs=np.arange(W,dtype=np.float32)
    for s in S:
        c=np.zeros(W,np.float32)
        for k in range(8):
            r=cv2.remap(g[N+k+N:N+k+N+1],(xs+s*N)[None].astype(np.float32),np.zeros((1,W),np.float32),1,borderMode=cv2.BORDER_REPLICATE)[0];c+=np.abs(r-g[N+k])
        cost.append(cv2.GaussianBlur(c[None],(0,0),SG)[0]+.6*abs(s))
    sl=S[np.argmin(np.array(cost),0)].astype(np.float32);sl=cv2.medianBlur(sl[None],5)[0];sl=cv2.GaussianBlur(sl[None],(0,0),SG*.7)[0]
    mx=np.repeat((xs+sl*N)[None],N+4,0).astype(np.float32);my=np.repeat(np.arange(N+4,dtype=np.float32)[:,None]+N,W,1)
    ex=cv2.remap(a,mx,my.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    # match continuation to the first real row
    m=np.zeros((1,W),np.float32)
    for x0,x1 in obj: m[0,x0:x1]=1
    m=cv2.GaussianBlur(m,(0,0),2)[...,None];new=pl*(1-m)+ex*m
    fa=np.ones((N+4,1,1),np.float32);fa[N:]=np.array([.8,.55,.3,.1],np.float32)[:,None,None]
    out[:N+4]=new*fa+a[:N+4]*(1-fa);return out
def fix(k,top=(),bot=()):
    a=cv2.imread(V+P[k][0]+'.png');b=cv2.imread(f'pl-{k}.png');a=edge(a,b,top);a=edge(a[::-1],b[::-1],bot,28 if k in('living','b2','mb0') else 7,6)[::-1]
    if k=='mb1':   # the model darkens its own last rows: light of the floor continued from the rows above (light only, joints stay)
        a=a.copy();r=cv2.GaussianBlur(a[1498:1514].mean(0)[None],(0,0),14)+4;x=np.clip((np.arange(2720)-1330)/60,0,1)[None,:,None]
        for y in range(1514,1530): c=cv2.GaussianBlur(a[y][None],(0,0),14)+4;w=min(1,(y-1513)/5)*x;a[y]=(a[y][None]*(1+w*(np.clip(r/c,.6,2.2)-1)))[0]
    return a.clip(0,255).round().astype(np.uint8)
O=dict(living=([(36,140),(1505,1545)],[(372,2530)]),mb0=([(330,560)],[(150,2560)]),mb1=([(440,560)],[(0,0)]),b2=([(330,480)],[(0,180),(835,1312)]),b1=([(0,0)],[(0,0)]))
if __name__=='__main__':
    for k in sys.argv[1:] or O:
        im=fix(k,*O[k]);cv2.imwrite(f'a0-{k}.png',im);v=cv2.imread(V+P[k][0]+'.png');o=[]
        for s in(slice(0,44),slice(1486,1530)):
            for x in(0,1360): o+=[cv2.resize(i[s,x:x+1360],None,fx=1.5,fy=1.5,interpolation=cv2.INTER_CUBIC) for i in(v,im)]+[np.full((6,2040,3),(0,0,255),np.uint8)]
        
