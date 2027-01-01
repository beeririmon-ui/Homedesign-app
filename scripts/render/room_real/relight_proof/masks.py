"""Masks of the five test objects in mb1--v5 and in the original hero (fb148 defaults-MB1--v3), and the proof that the hard products are the seller pixels:
the seller cut, resized to the object's box and ECC-registered, against the frame (correlation of the fine detail, mean colour dE)."""
from rl import *
a=cv2.imread(O+'mb1--v5.png');F=dict(np.load(PM+'shadow/mb1-masks-final.npz'));N={k:F[k] for k in ['shelfL','shelfR','pitcher','jar']}
CUT=dict(shelfL='shelfL',shelfR='amph',lamp='lamp',pitcher='jug',jar='jar');BOX=dict(lamp=[1817,396,1942,553]);rep={}
for k in OBJ:
  c=cv2.imread(C71+'cut/'+CUT[k]+'.png',-1);ys,xs=np.nonzero(c[...,3]>128);c=c[ys.min():ys.max()+1,xs.min():xs.max()+1]
  if k in N: ys,xs=np.nonzero(N[k]);b=[xs.min(),ys.min(),xs.max()+1,ys.max()+1]
  else: b=BOX[k]
  p=12;w,h=b[2]-b[0],b[3]-b[1];r=cv2.resize(c,(w,h),interpolation=cv2.INTER_AREA);r=cv2.copyMakeBorder(r,p,p,p,p,cv2.BORDER_CONSTANT,value=(0,0,0,0))
  crop=a[b[1]-p:b[3]+p,b[0]-p:b[2]+p];al=r[...,3].astype(np.float32)/255;g1=cv2.cvtColor(crop,cv2.COLOR_BGR2GRAY).astype(np.float32);g0=cv2.cvtColor(r[...,:3],cv2.COLOR_BGR2GRAY).astype(np.float32)
  wm=np.eye(2,3,dtype=np.float32)
  try: cc,wm=cv2.findTransformECC(g1,g0,wm,cv2.MOTION_AFFINE,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,200,1e-5),(cv2.erode(al,np.ones((5,5)))>.5).astype(np.uint8)*255,5)
  except cv2.error as e: cc=None;wm=np.eye(2,3,dtype=np.float32)
  rw=cv2.warpAffine(r,wm,(r.shape[1],r.shape[0]),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP);aw=rw[...,3]>128;inn=cv2.erode(aw.astype(np.uint8),np.ones((5,5),np.uint8))>0
  hp=lambda x: x-cv2.GaussianBlur(x,(0,0),2.5);d0=hp(cv2.cvtColor(rw[...,:3],cv2.COLOR_BGR2GRAY).astype(np.float32))[inn];d1=hp(g1)[inn]
  de=float(np.linalg.norm(lab(rw[...,:3])[inn].mean(0)-lab(crop)[inn].mean(0)))
  rep[k]=dict(detail_corr=round(float(np.corrcoef(d0,d1)[0,1]),3),mean_dE76_vs_seller=round(de,1),ecc=None if cc is None else round(float(cc),3),shift_px=[round(float(wm[0,2]),1),round(float(wm[1,2]),1)])
  if k=='lamp':
    m=np.zeros(a.shape[:2],np.uint8);m[b[1]-p:b[3]+p,b[0]-p:b[2]+p]=aw*255;N[k]=m
np.savez_compressed(W+'masks-now.npz',**N);json.dump(rep,open(W+'seller-pixels.json','w'),indent=1);print(json.dumps(rep))
# hero masks from the layer alphas
H={}
for k,v in HERO.items():
  al=cv2.imread(F148+'layers/MB1/'+v+'.png',-1)[...,3]
  if k=='lamp': al[:,:1700]=0
  H[k]=(al>128).astype(np.uint8)*255
np.savez_compressed(W+'masks-hero.npz',**H)
