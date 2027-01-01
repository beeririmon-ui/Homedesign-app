"""Round 2 result. Base = v5 with the lamp of the code variant (r2_lamp_a.py). The accepted takes return (objects only, 5 px soft): shelf-1 (both vases), table-1 (pitcher), jar-2 (jar).
Then A's finishing on the four repainted objects and nothing else: soften to the room's grain, light wrap of 1.2 px, 0.7 blur on the edge band. No tint, no shading, no lamp light.
Writes relight/r2.png (lamp = code) and relight/r2-lampb.png (the same with the rejected model lamp, for the sheet only)."""
from r2 import *
from back import back
a5=cv2.imread(O+'mb1--v5.png');M=now_masks();GR=dict(shelfL=2.4,shelfR=1.8,pitcher=3.3,jar=3.3,lamp=8.0)
def grain(img,inner):
  g=cv2.cvtColor(img.clip(0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32);return 1.4826*float(np.median(np.abs((g-cv2.GaussianBlur(g,(0,0),1.0))[inner])))
def finish(img,objs,rep):
  out=img.astype(np.float32);allm=np.zeros(img.shape[:2],np.uint8)
  for m in M.values(): allm|=m.astype(np.uint8)
  bg=cv2.GaussianBlur(cv2.inpaint(img,cv2.dilate(allm,np.ones((7,7),np.uint8))*255,6,cv2.INPAINT_TELEA),(0,0),3).astype(np.float32)
  for k in objs:
    m=M[k];mu=m.astype(np.uint8);inner=cv2.erode(mu,np.ones((7,7),np.uint8))>0;g0=grain(out,inner);sg=0.0;o=out
    if g0>GR[k]:
      for s in np.arange(.3,2.01,.1):
        b=cv2.GaussianBlur(out,(0,0),float(s))
        if grain(b,inner)<=GR[k]: break
      sg=float(s);o=b
    A=np.clip((cv2.GaussianBlur(mu.astype(np.float32),(0,0),1.2)-.5)*2,0,1)[...,None];res=o*A+bg*(1-A);out[m]=res[m]
    band=(cv2.dilate(mu,np.ones((5,5),np.uint8))>0)&~(cv2.erode(mu,np.ones((5,5),np.uint8))>0);out[band]=cv2.GaussianBlur(out,(0,0),.7)[band];rep[k]=dict(grain_of_take=round(g0,2),soften_sigma=round(sg,2))
  return out.clip(0,255).astype(np.uint8)
def build(base,lampb):
  x=base
  for z,take,objs in (('shelf',1,['shelfL','shelfR']),('table',1,['pitcher']),('jar',2,['jar']))+((('lamp',1,['lamp']),) if lampb else ()):
    x,_,_=back(f'{W}r2-{z}-{take}.png',ZONE[z]['crop'],x,objs,grow=5,fe=2.0)
  rep={};x=finish(x,['shelfL','shelfR','pitcher','jar']+(['lamp'] if lampb else []),rep);return x,rep
r,rep=build(cv2.imread(W+'r2-lamp-a.png'),False);cv2.imwrite(W+'r2.png',r);json.dump(rep,open(W+'r2-finish.json','w'),indent=1);print(rep)
rb,repb=build(cv2.imread(W+'r2-nohalo.png'),True);cv2.imwrite(W+'r2-lampb.png',rb);print(repb['lamp'])
G=gate(r,a5,M,OBJ);Gb=gate(rb,a5,M,['lamp']);json.dump(dict(result=G,lamp_model=Gb,limits=GATE),open(W+'r2-gate-final.json','w'),indent=1)
for k,v in G.items(): print(k,v)
print('lamp b',Gb['lamp'])
allm=np.zeros(a5.shape[:2],np.uint8)
for m in M.values(): allm|=m.astype(np.uint8)
far=cv2.dilate(allm,np.ones((31,31),np.uint8))==0;ch=(r!=a5).any(2);ys,xs=np.nonzero(ch&far);print('changed beyond 15 px of the objects:',int((ch&far).sum()),'box',(xs.min(),ys.min(),xs.max(),ys.max()) if len(xs) else None)
