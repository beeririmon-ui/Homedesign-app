"""FB177: the final frame and the owner's sheet. mb1--v8-whole.png = take 1 registered to the frame, untouched. mb1--v8.png = the same with the two wall lamps of the wide-crop fixes
(fixR-1 right, fixL-2 left) and the take's magenta cast taken out (low-frequency tone, sigma 60, towards the input frame, within +-10 %).
Sheet: row 1 full frames, reduced: 1 original hero, 2 crop method (where it stopped: v6d + the accepted right lamp), 3 whole frame with the full brief (mb1--v8);
rows 2-3 the same three at x1: ledge and right wall lamp, right bedside table. Digits only."""
from room import *
import hashlib
inp=cv2.imread(W+'whole-input.png').astype(np.float32);x=cv2.imread(W+'whole-final.png').astype(np.float32)
tone=np.clip(cv2.GaussianBlur(inp,(0,0),60)/np.maximum(cv2.GaussianBlur(x,(0,0),60),1e-3),.9,1.1);out=(x*tone).clip(0,255).astype(np.uint8);cv2.imwrite(O+'mb1--v8.png',out);cv2.imwrite(O+'mb1--v8-whole.png',cv2.imread(W+'whole-1-reg.png'))
for f in ('mb1--v8-whole.png','mb1--v8.png'): print(f,hashlib.sha256(open(O+f,'rb').read()).hexdigest())
h=cv2.imread(F148+'defaults-MB1--v3.webp');V=[h,inp.astype(np.uint8),out];g=14
def lab_(im,n):
  bar=np.full((50,im.shape[1],3),255,np.uint8);cv2.putText(bar,str(n),(8,40),cv2.FONT_HERSHEY_SIMPLEX,1.3,(0,0,0),3,cv2.LINE_AA);return np.vstack([bar,im])
def row(cells):
  H=max(c.shape[0] for c in cells);r=[]
  for c in cells:
    p=np.full((H,c.shape[1],3),255,np.uint8);p[:c.shape[0]]=c;r+=[p,np.full((H,g,3),255,np.uint8)]
  return np.hstack(r[:-1])
q1=[1150,320,2050,660];q2=[1700,720,2080,960];R_=[row([lab_(cv2.resize(v,(1360,765),interpolation=cv2.INTER_AREA),i+1) for i,v in enumerate(V)]),row([lab_(v[q1[1]:q1[3],q1[0]:q1[2]],i+1) for i,v in enumerate(V)]),row([lab_(v[q2[1]:q2[3],q2[0]:q2[2]],i+1) for i,v in enumerate(V)])]
Wm=max(r.shape[1] for r in R_);rows=[]
for r in R_:
  p=np.full((r.shape[0]+g,Wm,3),255,np.uint8);p[:r.shape[0],:r.shape[1]]=r;rows.append(p)
cv2.imwrite(PM+'whole-brief-proof.jpg',np.vstack(rows),[1,90])
M=masks('mb1');G={}
for k in ('sill','shelfL','shelfR','nvase','pitcher','jar','lampL','lampR'):
  G[k]=gate1(k,out,'mb1',M,lit=k.startswith('lamp'));r=measure(out,M[k],np.any([M[j] for j in M if j!=k],0));G[k].update(edge_px=r['edge_px'],grain=r['grain_obj'],dL_window_far=r['dL_window_minus_far']);print(k,G[k]['dE76'],G[k]['dL'],G[k]['dab'],G[k]['outline_iou'],G[k]['pattern_corr'],G[k]['width_ratio'],G[k]['height_ratio'],G[k]['fails'],r['edge_px'],r['grain_obj'],r['dL_window_minus_far'])
json.dump(G,open(W+'whole-v8-gate.json','w'),indent=1)
for n,q in dict(wall=[1380,150,1560,400],floor=[300,1380,600,1500]).items(): print(n,[np.round(lab(v[q[1]:q[3],q[0]:q[2]]).reshape(-1,3).mean(0),1).tolist() for v in V])
# boxes measured on the painting (closed silhouettes)
import fidelity_seg as fs
B={}
for k in ('sill','shelfL','shelfR','nvase','pitcher','jar','lampL','lampR'):
  s=fs.seg(out,k,M);ys,xs=np.nonzero(s);B[k]=[int(xs.min()),int(ys.min()),int(xs.max())+1,int(ys.max())+1]
json.dump(B,open(W+'whole-v8-boxes.json','w'));print(B)
