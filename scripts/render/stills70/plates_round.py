"""plates_round.py <out.png> [take 2|4]: the straw plates seen from the front ($0). Each plate of our own take (raw) is cut on its fitted rim
ellipse and rectified to a circle by a homography, with the middle of the bowl brought back to the centre, set at 36/31/31/20 cm in the same order, with one soft wall shadow to the right."""
import sys,os
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H+'/../stills30')
import numpy as np,cv2,flat as F
T=sys.argv[2] if len(sys.argv)>2 else '2';R=H+f'/../../../assets/renders/stills-2026-12-31/raw/straw-plates-{T}.webp';SS=2;N=1024*SS;PX=8.9*SS
im=cv2.imread(R)[...,::-1]/255.;Rt,_=F.ratio(im)
E=lambda n:cv2.getStructuringElement(2,(n,n));m=F.segm(R).astype(np.uint8)          # isnet, as in post.py: W_STILLS30/seg
n,lb,st,ce=cv2.connectedComponentsWithStats(m);ids=sorted(range(1,n),key=lambda z:-st[z,4])[:4];P=[]
for z in ids:
    k,_=cv2.findContours((lb==z).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);h=cv2.convexHull(max(k,key=len));P.append((cv2.fitEllipse(h),lb==z))
P.sort(key=lambda p:p[0][0][1]);top,bot=P[0],P[3];lf,rt=sorted(P[1:3],key=lambda p:p[0][0][0])
# the last value: how far the middle of the bowl is seen off the rim's centre, in radii (read on the straight rectified plate)
LAY=[(top,36,0,-200,(.10,-.012)),(lf,31,-240,0,(.135,0)),(rt,31,240,0,(.075,-.01)),(bot,20,0,96,(.035,-.01))];LAY=[l[:4]+((0,0),) for l in LAY] if T=='4' else LAY;out=np.ones((N,N,3));A=np.zeros((N,N),np.float32)
for (e,mk),cm,x,y,b in LAY:
    (cx,cy),(d1,d2),an=e;t=np.radians(an);u=np.array([np.cos(t),np.sin(t)])*d1/2;v=np.array([-np.sin(t),np.cos(t)])*d2/2;c0=np.array([cx,cy]);r=cm*PX/2
    C=np.array([N/2+x*SS,N/2+(y+88)*SS]);un,vn=u/np.linalg.norm(u)*r,v/np.linalg.norm(v)*r;src=np.float32([c0+u,c0+v,c0-u,c0-v]);dst=np.float32([C+un,C+vn,C-un,C-vn]);M=cv2.getPerspectiveTransform(src,dst)
    print(cm,'ellipse',round(d1),round(d2),'angle',round(an),'ratio',round(min(d1,d2)/max(d1,d2),3))
    k,_=cv2.findContours(mk.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);sol=np.zeros(mk.shape,np.uint8);cv2.drawContours(sol,k,-1,1,-1);sol=cv2.erode(sol,E(3))
    good=sol>0;_,lbl=cv2.distanceTransformWithLabels((~good).astype(np.uint8),2,5,labelType=cv2.DIST_LABEL_PIXEL);yy,xx=np.nonzero(good);ix=np.zeros(lbl.max()+1,int);ix[lbl[yy,xx]]=np.arange(len(yy));q=ix[lbl];Q=Rt[yy[q],xx[q]]
    Y,X=np.mgrid[0:N,0:N].astype(np.float32);px,py=(X-C[0])/r,(Y-C[1])/r;f=np.clip(1-px**2-py**2,0,1);X2,Y2=X+b[0]*r*f,Y+b[1]*r*f;I=np.linalg.inv(M);D=I[2,0]*X2+I[2,1]*Y2+I[2,2]   # a shallow round bowl: depth falls with 1-r^2
    mx=((I[0,0]*X2+I[0,1]*Y2+I[0,2])/D).astype(np.float32);my=((I[1,0]*X2+I[1,1]*Y2+I[1,2])/D).astype(np.float32);wp=lambda q:cv2.remap(q.astype(np.float32),mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT)
    a=wp(cv2.GaussianBlur(sol.astype(np.float32),(0,0),.8));a=np.clip((a-.5)*2.2+.5,0,1);w=np.clip(wp(Q),0,None)
    out=out*(1-a[...,None])+w*a[...,None];A=np.maximum(A,a)
sh=lambda dx,dy,s:cv2.GaussianBlur(cv2.warpAffine(A,np.float32([[1,0,dx*SS],[0,1,dy*SS]]),(N,N)),(0,0),s*SS)
S=.22*sh(15,18,10)+.10*sh(5,6,4);bg=1-S[...,None]*np.array([.84,1.,1.22]);o=bg*(1-A[...,None])+out*A[...,None]
o=np.stack([cv2.resize(o[...,i],(1024,1024),interpolation=cv2.INTER_AREA) for i in range(3)],-1);a=cv2.resize(A,(1024,1024),interpolation=cv2.INTER_AREA)
o=o+(1-np.clip(o/.25,0,1))*.013*a[...,None];F.save(o,sys.argv[1]);cv2.imwrite(sys.argv[1].replace('.png','-mask.png'),((a>.5)*255).astype(np.uint8))
