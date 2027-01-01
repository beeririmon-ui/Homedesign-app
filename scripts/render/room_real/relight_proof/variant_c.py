"""Variant C: the light of B on the seller-true texture. Per object: the softened texture of A's step 1 (v5 pixels, soften only), times the low-frequency luminance ratio B2/v5
inside the object (blur 18 % of its width, so that only light passes and not B's pattern; within 0.65-1.35), plus B2's low-frequency colour cast at 50 %, then A's light wrap. No shape change, no pattern change."""
from rl import *
a=cv2.imread(O+'mb1--v5.png');b=cv2.imread(W+'b2.png').astype(np.float32);M=now_masks();A_=json.load(open(W+'a-params.json'));out=a.astype(np.float32);af=a.astype(np.float32)
allm=np.zeros(a.shape[:2],np.uint8)
for m in M.values(): allm|=m.astype(np.uint8)
bg=cv2.GaussianBlur(cv2.inpaint(a,cv2.dilate(allm,np.ones((7,7),np.uint8))*255,6,cv2.INPAINT_TELEA),(0,0),3).astype(np.float32);rep={}
def mblur(x,f,s): return cv2.GaussianBlur(x*f,(0,0),s)/np.maximum(cv2.GaussianBlur(f,(0,0),s),1e-3)
for k,m in M.items():
  mu=m.astype(np.uint8);f=cv2.erode(mu,np.ones((3,3),np.uint8)).astype(np.float32);ys,xs=np.nonzero(m);w=xs.max()-xs.min()+1;s=max(w*.18,6.0)
  sg=A_[k]['soften_sigma'];o=cv2.GaussianBlur(af,(0,0),sg) if sg else af.copy()
  La,Lb=lab(af),lab(b);ratio=np.clip(mblur(Lb[...,0],f,s)/np.maximum(mblur(La[...,0],f,s),1),.65,1.35)
  Lo=lab(o);Lo[...,0]=np.clip(Lo[...,0]*ratio,0,100)
  for c in (1,2): Lo[...,c]+=.5*(mblur(Lb[...,c],f,s)-mblur(La[...,c],f,s))
  o=cv2.cvtColor(Lo,cv2.COLOR_LAB2BGR)*255
  Al=np.clip((cv2.GaussianBlur(mu.astype(np.float32),(0,0),A_[k]['wrap'])-.5)*2,0,1)[...,None];res=o*Al+bg*(1-Al);out[m]=res[m]
  band=(cv2.dilate(mu,np.ones((5,5),np.uint8))>0)&~(cv2.erode(mu,np.ones((5,5),np.uint8))>0);out[band]=cv2.GaussianBlur(out,(0,0),.7)[band]
  inn=cv2.erode(mu,np.ones((7,7),np.uint8))>0;rep[k]=dict(ratio_mean=round(float(ratio[inn].mean()),3),ratio_p5=round(float(np.percentile(ratio[inn],5)),3),ratio_p95=round(float(np.percentile(ratio[inn],95)),3))
out=out.clip(0,255).astype(np.uint8);cv2.imwrite(W+'c.png',out);json.dump(rep,open(W+'c-params.json','w'),indent=1);print(rep)
q=[1230,380,1980,940];cv2.imwrite(W+'t_c.jpg',np.vstack([cv2.resize(x[q[1]:q[3],q[0]:q[2]],None,fx=1.6,fy=1.6,interpolation=cv2.INTER_CUBIC) for x in (cv2.imread(W+'b2.png'),out)]),[1,88])
