"""still.py ($0): the studio still of each toy: its cut on the studio field 92/1/7, shadow in code to the lower right (stills30/grey.py), 0.72 of a 1024 square"""
import sys,os; W=os.environ.get('W163','/tmp/claude-0/s/413234451779/scratchpad/fb163b/'); os.environ['W_STILLS30']=W+'st/'; sys.path[:0]=['/home/user/homedesign-app/scripts/render/stills30']
import json,cv2,numpy as np, flat; from grey import shadow; S=W+'st/'; os.makedirs(S+'out',exist_ok=True); flat.S=S
G={'bus':(1.12,(1,1,1),1.35,0),'bunny-dress':(1.12,(1.045,1.,.92),1.25,1.2),'bunny-striped':(1.12,(1.045,1.,.92),1.25,1.2),'lion':(1.1,(1,1,1),1.25,0),'monkey':(1.1,(1,1,1),1.25,0)}
def fall(A,xx,r):      # only near the toy, nothing to its left: the key is on the upper left
    d=cv2.distanceTransform((A<.5).astype(np.uint8),cv2.DIST_L2,5); x0=np.nonzero((A>.5).any(0))[0].min()-188; return np.clip(1-d/r,0,1)**1.2*np.clip((xx-x0-10)/60,0,1)
def run(i):
    g,t,sh,legs=G[i]; Z=np.load(W+f'cut/{i}.npz'); P,a=Z['P'].astype(float),Z['a']; N=1024; big=1400; o=188; A=np.zeros((big,big),np.float32); A[o:o+N,o:o+N]=a; X=np.ones((big,big,3)); X[o:o+N,o:o+N]=P
    X=X*g*np.array(t)
    if legs: yy=np.mgrid[0:big,0:big][0]-o; q=np.clip((yy-770)/110,0,1)[...,None]; X=X*(1+(legs-1)*q)*(1+q*np.array([.03,0,-.05]))
    sr=np.ones((big,big),np.float32); sr[o:o+N,o:o+N]=Z['S']; yy,xx=np.mgrid[0:big,0:big]-o; e=np.minimum(np.minimum(xx,N-1-xx),N-1-yy); sr=1-(1-sr)*np.clip(e/110,0,1)*np.clip((yy-(.55 if i=='bus' else .84)*N)/(60 if i!='bus' else 100),0,1)*fall(A,xx,150 if i=='bus' else 70); Sh=np.minimum(sr**1.0,1-(1-shadow(A>.5,st=sh))*.6)[...,None]**np.array([.90,1.,1.13]); mx=(X).max(2); X=np.where((mx>.88)[...,None],X*((.88+.1*np.tanh((mx-.88)/.1))/np.maximum(mx,1e-6))[...,None],X)
    R=A[...,None]*X/flat.FIELD+(1-A[...,None])*Sh; m=A>.5; f,mo,k=flat.frame(R,m,.72); f=flat.tidy(flat.quiet(f,mo),mo); np.save(S+f'out/{i}.npy',f.astype(np.float16)); flat.save(f,S+f'out/{i}.png'); cv2.imwrite(S+f'out/{i}-mask.png',mo.astype(np.uint8)*255); return flat.check(i,f,mo,k)
if __name__=='__main__':
    for i in sys.argv[1:] or G: run(i)
    q=[cv2.resize(cv2.imread(S+f'out/{i}.png'),(800,800),interpolation=cv2.INTER_AREA) for i in G]; q.append(q[0]*0); cv2.imwrite(W+'v/stills.jpg',np.vstack([np.hstack(q[:3]),np.hstack(q[3:])]))
