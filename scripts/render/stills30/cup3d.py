# the faceted cup in code: square top 6.3 (aligned), square foot 8 turned 45 deg, 10 tall; eight triangles; walnut tone; studio backdrop, soft key from the upper left
import numpy as np,cv2
S=__import__('os').environ.get('W_STILLS30','/tmp/claude-0/s/413234451779/scratchpad/stills/'); N=2048
def rot(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s],[s,c]])
t=6.3/2; T=np.array([[-t,-t],[t,-t],[t,t],[-t,t]]); b=8/np.sqrt(2)*1.0; B=np.array([[0,-b],[b,0],[0,b],[-b,0]])
yaw=np.radians(14); T=T@rot(yaw).T; B=B@rot(yaw).T
top=np.c_[T,np.full(4,10.)]; bot=np.c_[B,np.zeros(4)]; it=5.1/2; I=np.array([[-it,-it],[it,-it],[it,it],[-it,it]])@rot(yaw).T; inn=np.c_[I,np.full(4,10.)]; flo=np.c_[I*.98,np.full(4,1.5)]
el=np.radians(30); D=60; f=np.array([0,np.cos(el),-np.sin(el)]); cam=np.array([0,0,4.6])-f*D; rt=np.array([1.,0,0]); up=np.cross(rt,f)
def P(p): q=np.asarray(p)-cam; z=q@f; return np.stack([N/2+q@rt/z*D*N*.054,N/2-q@up/z*D*N*.054],-1)
L=np.array([-.85,-.3,.5]); L/=np.linalg.norm(L); im=np.full((N,N,3),(219,231,240),np.float32); rng=np.random.default_rng(3)
g=cv2.GaussianBlur(rng.normal(0,1,(N,N)).astype(np.float32),(0,0),sigmaX=5,sigmaY=160); g/=g.std(); g2=cv2.GaussianBlur(rng.normal(0,1,(N,N)).astype(np.float32),(0,0),sigmaX=1.6,sigmaY=60); g2/=g2.std(); 
src=cv2.imread(S+'raw/hole-board.png')[290:800,400:660].astype(np.float32); lo=cv2.GaussianBlur(src,(0,0),60); src=src/lo; src=cv2.resize(src,None,fx=3.2,fy=3.2,interpolation=cv2.INTER_CUBIC); src=np.vstack([np.hstack([src,src[:,::-1],src]),np.hstack([src,src[:,::-1],src])[::-1]]); src=np.vstack([src]*2)[:N,:N]; src=np.pad(src,((0,max(0,N-src.shape[0])),(0,max(0,N-src.shape[1])),(0,0)),mode='reflect'); wood=src.mean(2)
sh=np.zeros((N,N),np.float32); cv2.fillPoly(sh,[P(np.r_[bot+np.array([[2.2,1.,0]]),bot+np.array([[6.5,2.2,0]])][[0,1,5,6,2,3]]).astype(np.int32)],1); im*=(1-.22*cv2.GaussianBlur(sh,(0,0),60))[...,None]; c=np.zeros((N,N),np.float32); cv2.fillPoly(c,[P(bot*1.03).astype(np.int32)],1); im*=(1-.4*cv2.GaussianBlur(c,(0,0),22))[...,None]
def face(v,k=1.):
    v=np.asarray(v); n=np.cross(v[1]-v[0],v[2]-v[0]); n/=np.linalg.norm(n); ce=v.mean(0)
    if n@(ce-np.array([0,0,5.]))<0: n=-n
    if n@(cam-ce)<0: return
    s=.40+.70*max(0,n@L); m=np.zeros((N,N),np.uint8); cv2.fillPoly(m,[P(v).round().astype(np.int32)],255,cv2.LINE_AA); a=(m/255.)[...,None]; col=np.array([52,72,106])*1.25*s*k; im[:]=im*(1-a)+a*col*np.roll(wood,(int(ce[0]*90),int(ce[1]*170+ce[2]*60)),(0,1))[...,None]
for i in range(4):
    face([top[i],top[(i+1)%4],bot[(i+1)%4]] if 0 else [top[i],top[(i+1)%4],bot[i]])
    face([bot[i],bot[(i+1)%4],top[(i+1)%4]])
m=np.zeros((N,N),np.uint8); cv2.fillPoly(m,[P(top).round().astype(np.int32)],255,cv2.LINE_AA); a=(m/255.)[...,None]; im[:]=im*(1-a)+a*np.array([52,72,106])*1.25*.98*wood[...,None]
m=np.zeros((N,N),np.uint8); cv2.fillPoly(m,[P(inn).round().astype(np.int32)],255,cv2.LINE_AA); hole=m/255.
for i in range(4):
    v=np.array([inn[i],inn[(i+1)%4],flo[(i+1)%4],flo[i]]); n=np.cross(v[1]-v[0],v[2]-v[0]); n/=np.linalg.norm(n); n=n if n@(np.array([0,0,5.])-v.mean(0))>0 else -n
    if n@(cam-v.mean(0))<0: continue
    q=np.zeros((N,N),np.uint8); cv2.fillPoly(q,[P(v).round().astype(np.int32)],255,cv2.LINE_AA); a=(q/255.*hole)[...,None]; im[:]=im*(1-a)+a*np.array([52,72,106])*(.38+.25*max(0,n@L))*wood[...,None]
q=np.zeros((N,N),np.uint8); cv2.fillPoly(q,[P(flo).round().astype(np.int32)],255,cv2.LINE_AA); a=(q/255.*hole)[...,None]; im[:]=im*(1-a)+a*np.array([52,72,106])*.3
E=np.zeros((N,N),np.float32)
for i in range(4):
    for p,q in ((top[i],bot[i]),(top[(i+1)%4],bot[i])):
        pp=P(np.array([p,q])).round().astype(int); 
        if (np.array(p)[:2]+np.array(q)[:2])@np.array([0,1])<.5: cv2.line(E,tuple(map(int,pp[0])),tuple(map(int,pp[1])),1,5,cv2.LINE_AA)
im*=(1+.10*cv2.GaussianBlur(E,(0,0),2.2))[...,None]; im=cv2.GaussianBlur(im,(0,0),1.1)
cv2.imwrite(S+'raw/cup3d.png',cv2.resize(np.clip(im,0,255).astype(np.uint8),(1024,1024),interpolation=cv2.INTER_AREA))
