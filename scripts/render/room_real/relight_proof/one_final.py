"""mb1--v10.png: the whole take (cast removed) with the three one-per-call products returned (object plus a few px), then, because their edge and grain fell outside the take's own range, softened to it
(grain of the take's ceramics at most 2.9, of its lamps at most 6.8; light wrap 1.0 px from the take's wall). Gates, measures, the sheet one-per-call.jpg."""
from room import *
from weave import weave
import hashlib,fidelity_seg as fs
BASE=W+'id-base.png';base=cv2.imread(BASE);M=masks('mb1');cur_=base.copy();KEY=dict(oneLamp='lampR',oneVase='shelfL',oneJar='jar');regs={}
for zone in KEY:
  cv2.imwrite(W+'one-cur.png',cur_);cur_,reg,info=ret('mb1',zone,1,src=W+'one-cur.png');regs[zone]=reg
raw=cur_.copy();out=cur_.astype(np.float32)
def grain(img,inner):
  g=cv2.cvtColor(img.clip(0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32);return 1.4826*float(np.median(np.abs((g-cv2.GaussianBlur(g,(0,0),1.0))[inner])))
rep={}
for zone,k in KEY.items():
  m=M[k];mu=m.astype(np.uint8);inner=cv2.erode(mu,np.ones((7,7),np.uint8))>0;target=6.8 if k.startswith('lamp') else 2.9;g0=grain(out,inner);sg=0.;o=out
  if g0>target:
    for s in np.arange(.3,1.51,.1):
      b=cv2.GaussianBlur(out,(0,0),float(s))
      if grain(b,inner)<=target: break
    sg=float(s);o=b
  T=fs.seg(out.clip(0,255).astype(np.uint8),k,M);bg=cv2.inpaint(out.clip(0,255).astype(np.uint8),cv2.dilate((T|m).astype(np.uint8),np.ones((5,5),np.uint8))*255,4,cv2.INPAINT_TELEA).astype(np.float32)
  A=np.clip((cv2.GaussianBlur((T|m).astype(np.float32),(0,0),1.0)-.5)*2,0,1)[...,None];res=o*A+bg*(1-A);out[T|m]=res[T|m];rep[k]=dict(grain_of_take_object=round(g0,2),soften_sigma=round(sg,2),target=target)
out=out.clip(0,255).astype(np.uint8);cv2.imwrite(O+'mb1--v10.png',out);rep['sha256']=hashlib.sha256(open(O+'mb1--v10.png','rb').read()).hexdigest()
G={}
for zone,k in KEY.items():
  G[k]={}
  for n,img in (('take',base),('returned',raw),('v10',out)):
    g=gate1(k,img,'mb1',M,lit=k.startswith('lamp'));r=measure(img,M[k],np.any([M[j] for j in M if j!=k],0));g.update(edge_px=r['edge_px'],grain=r['grain_obj'],dL_window_far=r['dL_window_minus_far']);g.pop('against');G[k][n]=g
    print(k,n,[g[x] for x in ('dE76','dL','dab','outline_iou','pattern_corr','width_ratio','height_ratio','edge_px','grain','dL_window_far')],g['fails'])
  G[k]['weave']=json.load(open(W+f'one-gate-{zone}.json'))['gate'].get('weave')
allm=np.zeros(base.shape[:2],np.uint8)
for k in KEY.values(): allm|=M[k].astype(np.uint8)
rep['changed_px_beyond_25px_of_the_three_objects']=int(((out!=base).any(2)&(cv2.dilate(allm,np.ones((51,51),np.uint8))==0)).sum());rep['gate']=G;json.dump(rep,open(W+'one-final.json','w'),indent=1);print({k:v for k,v in rep.items() if k!='gate'})
# sheet: per product 1 whole take, 2 result, at x1 and x2
g=14
def lab_(im,n):
  bar=np.full((50,im.shape[1],3),255,np.uint8);cv2.putText(bar,str(n),(8,40),cv2.FONT_HERSHEY_SIMPLEX,1.3,(0,0,0),3,cv2.LINE_AA);return np.vstack([bar,im])
def row(cells):
  Hh=max(c.shape[0] for c in cells);r=[]
  for c in cells:
    p=np.full((Hh,c.shape[1],3),255,np.uint8);p[:c.shape[0]]=c;r+=[p,np.full((Hh,g,3),255,np.uint8)]
  return np.hstack(r[:-1])
Q=dict(lampR=([1560,300,2200,660],[1780,380,1980,580]),shelfL=([1040,400,1680,700],[1220,460,1400,650]),jar=([1600,700,2240,1000],[1770,760,1990,950]));rows=[]
for k,(q1,q2) in Q.items():
  rows.append(row([lab_(v[q1[1]:q1[3],q1[0]:q1[2]],i+1) for i,v in enumerate((base,out))]+[lab_(cv2.resize(v[q2[1]:q2[3],q2[0]:q2[2]],None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC),i+1) for i,v in enumerate((base,out))]))
Wm=max(r.shape[1] for r in rows);s=np.vstack([np.hstack([r,np.full((r.shape[0],Wm-r.shape[1],3),255,np.uint8)]) for r in rows]);cv2.imwrite(PM+'one-per-call.jpg',s,[1,90]);print(s.shape);cv2.imwrite(W+'t_s.jpg',cv2.resize(s,None,fx=.8,fy=.8,interpolation=cv2.INTER_AREA),[1,86])
cv2.imwrite(W+'t_x1.jpg',out[280:1010,1000:2300],[1,86])
