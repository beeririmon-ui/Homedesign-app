"""Judge a whole-frame take: register it to the input (ECC, affine, whole frame), measure the drift of the room (SIFT matches per zone, px at frame size, after registration),
then the fidelity gate of every product against its seller cut, and the 'pasted' measures (edge, grain). python3.12 whole_judge.py <take.png> <name>"""
from room import *
from weave import weave
def register(path):
  inp=cv2.imread(W+'whole-input.png');t=cv2.resize(cv2.imread(path),(2720,1530),interpolation=cv2.INTER_AREA);g0=cv2.cvtColor(inp,cv2.COLOR_BGR2GRAY).astype(np.float32);g1=cv2.cvtColor(t,cv2.COLOR_BGR2GRAY).astype(np.float32);wm=np.eye(2,3,dtype=np.float32)
  s=.25;cc,wm=cv2.findTransformECC(cv2.resize(g0,None,fx=s,fy=s),cv2.resize(g1,None,fx=s,fy=s),wm,cv2.MOTION_AFFINE,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,300,1e-6),None,5);wm[:,2]/=s
  reg=cv2.warpAffine(t,wm,(2720,1530),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REFLECT);return inp,reg,dict(ecc=round(float(cc),4),affine=[[round(float(x),4) for x in r] for r in wm])
ZONES=dict(window=[100,60,780,800],ledge=[880,590,2400,660],headboard=[1080,640,1760,800],left_table=[850,820,1090,900],right_table=[1690,900,2030,1260],beams=[600,0,1700,150],floor=[0,1200,2720,1530],bed=[300,850,1750,1450])
def drift(inp,reg):
  sift=cv2.SIFT_create(12000);k0,d0=sift.detectAndCompute(cv2.cvtColor(inp,cv2.COLOR_BGR2GRAY),None);k1,d1=sift.detectAndCompute(cv2.cvtColor(reg,cv2.COLOR_BGR2GRAY),None);m=cv2.BFMatcher().knnMatch(d0,d1,k=2)
  P=np.array([[*k0[a.queryIdx].pt,*k1[a.trainIdx].pt] for a,b in m if a.distance<.7*b.distance]);P=P[np.hypot(P[:,0]-P[:,2],P[:,1]-P[:,3])<40];out={}
  for n,q in ZONES.items():
    s=P[(P[:,0]>=q[0])&(P[:,0]<q[2])&(P[:,1]>=q[1])&(P[:,1]<q[3])];d=np.hypot(s[:,0]-s[:,2],s[:,1]-s[:,3]) if len(s) else np.array([np.nan])
    out[n]=dict(matches=int(len(s)),median_px=None if not len(s) else round(float(np.median(d)),2),p90_px=None if not len(s) else round(float(np.percentile(d,90)),2),dx=None if not len(s) else round(float(np.median(s[:,2]-s[:,0])),2),dy=None if not len(s) else round(float(np.median(s[:,3]-s[:,1])),2))
  return out
if __name__=='__main__':
  path,name=sys.argv[1:3];inp,reg,info=register(path);cv2.imwrite(W+f'{name}-reg.png',reg);D=drift(inp,reg);M=masks('mb1');G={}
  for k in ('sill','shelfL','shelfR','nvase','pitcher','jar','lampL','lampR'):
    G[k]=gate1(k,reg,'mb1',M,lit=k.startswith('lamp'));r=measure(reg,M[k],np.any([M[j] for j in M if j!=k],0));G[k].update(edge_px=r['edge_px'],grain=r['grain_obj'],dL_window_far=r['dL_window_minus_far'])
  print(info);[print(k,v) for k,v in D.items()];[print(k,v) for k,v in G.items()];json.dump(dict(register=info,drift=D,gate=G),open(W+f'{name}-judge.json','w'),indent=1)
