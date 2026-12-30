"""guide.py ($0): inputs for the second takes, all our own: the bus drawn in 3D from measured cm; the bunnies' first takes with the ears set to the SKU's length"""
import cv2,numpy as np,os
W=os.environ.get('W163','/tmp/claude-0/s/413234451779/scratchpad/fb163b/'); N,SS=1024,3; os.makedirs(W+'guide',exist_ok=True)
def rnd(P,r,n=10):
    P=np.array(P,float); o=[]
    for i,p in enumerate(P):
        a,b=P[i-1],P[(i+1)%len(P)]; rr=r[i] if hasattr(r,'__len__') else r; u=p+(a-p)/np.linalg.norm(a-p)*rr; v=p+(b-p)/np.linalg.norm(b-p)*rr
        for t in np.linspace(0,1,n): o.append((1-t)**2*u+2*t*(1-t)*p+t*t*v)
    return np.array(o)
YAW,EL=np.radians(27),np.radians(9); K=66*SS; C=(np.array([5.1,2.8,1.25]))
def pr(x,z,y):       # x along the bus (front = +), z up, y depth away from the camera -> px, weak perspective
    p=np.stack(np.broadcast_arrays(np.asarray(x,float)-C[0],np.asarray(y,float)-C[2],np.asarray(z,float)-C[1]),-1)
    X=p[...,0]*np.cos(YAW)-p[...,1]*np.sin(-YAW)*-1*-1; X=p[...,0]*np.cos(YAW)+p[...,1]*np.sin(YAW)*-1; D=p[...,0]*-np.sin(YAW)*1+p[...,1]*np.cos(YAW)*1
    D=-p[...,0]*np.sin(YAW)-p[...,1]*0+p[...,1]*np.cos(YAW); X=p[...,0]*np.cos(YAW)+p[...,1]*np.sin(YAW)
    q=48/(48+D); return np.stack([N*SS/2+X*K*q,N*SS/2-(p[...,2]*np.cos(EL)+D*np.sin(EL))*K*q],-1)
im=np.full((N*SS,N*SS,3),(0x88,0x8A,0x8B),np.uint8)
def poly(P,c): cv2.fillPoly(im,[np.int32(np.round(P))],tuple(float(v) for v in c),cv2.LINE_AA)
WOOD=np.array((126,174,216.)); DARK=np.array((44,48,98.))
prof=rnd([(.1,.35),(0,4.3),(.55,5.2),(4,5.5),(7.6,5.2),(8.5,4.9),(9.05,3.2),(9.9,1.9),(9.75,.35)],[.5,.7,.6,1.2,.8,.5,.8,.7,.6])
win=[rnd([(a,3.25),(a,4.5),(b,4.5),(b,3.25)],.42) for a,b in((.75,2.05),(2.6,3.85),(4.4,5.65))]+[rnd([(6.2,3.25),(6.2,4.5),(7.55,4.45),(7.95,3.25)],.42)]
def wheel(cx,y0,y1):
    t=np.linspace(0,2*np.pi,90); r=1.33
    for y in np.linspace(y1,y0,40): poly(pr(cx+r*np.cos(t),r+r*np.sin(t),y),DARK*(.75 if y>y0+.05 else 1.))
    poly(pr(cx+r*np.cos(t),r+r*np.sin(t),y0),DARK*1.0)
# the far wheels, then the body from the far face to the near one, then the near wheels
for cx in(1.5,7.0): wheel(cx,2.55,3.45)
T=2.5
def solid():
    n=len(prof); E=[]
    poly(pr(prof[:,0],prof[:,1],T),WOOD*.6)
    for i in range(n):
        a,b=prof[i],prof[(i+1)%n]; d=b-a; nn=np.array([d[1],-d[0]])/(np.linalg.norm(d)+1e-9); nn=-nn       # outward for clockwise
        vis=nn@np.array([np.sin(YAW),np.sin(EL)]); E.append((vis,pr(np.array([a[0],b[0],b[0],a[0]]),np.array([a[1],b[1],b[1],a[1]]),np.array([0,0,T,T])),.80+.28*max(nn[1],0)-.10*max(nn[0],0)))
    for v,P,s in sorted(E,key=lambda e:e[0]): poly(P,WOOD*np.clip(s,.5,1.05))
solid()
G=np.array((0x88,0x8A,0x8B))
poly(pr(prof[:,0],prof[:,1],0),WOOD)
for k,w in enumerate(win):
    z=np.zeros((N*SS,N*SS),np.uint8); cv2.fillPoly(z,[np.int32(pr(w[:,0],w[:,1],0))],255); thr=np.zeros_like(z); cv2.fillPoly(thr,[np.int32(pr(w[:,0],w[:,1],T))],255)
    im[z>0]=WOOD*.62; im[(z>0)&(thr>0)]=G
    if k in(0,2):
        c=pr(w[:,0].mean()+(.1 if k else -.1),3.25+.5,1.1); m=np.zeros_like(z); cv2.circle(m,tuple(int(v) for v in c),int(.5*K),255,-1); im[(m>0)&(z>0)]=(205,208,212); cv2.circle(im,(int(c[0]-.15*K),int(c[1]-.18*K)),int(.1*K),(250,250,250),-1)
def ln(P,w,c=(52,84,132)): cv2.polylines(im,[np.int32(pr(np.array(P)[:,0],np.array(P)[:,1],0))],False,c,int(w*K),cv2.LINE_AA)
t=np.linspace(0,np.pi/2,20); ln([(.15,2.75),(7.6,2.75)]+[(7.6+1.0*np.sin(a),1.6+1.15*np.cos(a)) for a in t]+[(8.7,1.0)],.07)
for z in(2.5,2.3,2.1): ln([(.1,z),(.75,z)],.05)
ln([(6.0,2.2),(6.35,2.2)],.12); c=pr(8.95,1.45,0); cv2.circle(im,tuple(int(v) for v in c),int(.19*K),(48,76,122),-1,cv2.LINE_AA)
for cx in(1.5,7.0): wheel(cx,-.85,-.02)
o=cv2.resize(im,(N,N),interpolation=cv2.INTER_AREA); m=np.abs(o.astype(int)-G).max(2)>12; ys,xs=np.nonzero(m); print('bus drawing w/h',np.ptp(xs)/np.ptp(ys)); cv2.imwrite(W+'guide/bus.png',o)
for i,(y1,k) in {'bunny-dress':(228,.66),'bunny-striped':(215,.66)}.items():       # rows above the crown (800 scale) squeezed to the crown
    a=cv2.imread(W+f'raw/{i}.png').astype(np.float32); H=a.shape[0]; Y=y1/800*H; yy,xx=np.mgrid[0:H,0:H].astype(np.float32); s=np.clip((Y-yy)/(.03*H),0,1); src=np.where(yy<Y,Y-(Y-yy)/k,yy).astype(np.float32); cv2.imwrite(W+f'guide/{i}.png',cv2.remap(a,xx,src,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE))
q=[cv2.imread(W+f'guide/{i}.png') for i in('bus','bunny-dress','bunny-striped')]; cv2.imwrite(W+'v/guide.jpg',np.hstack([cv2.resize(x,(760,760),interpolation=cv2.INTER_AREA) for x in q]))
