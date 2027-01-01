"""Identity of every variant against the seller cut-out and the card: outline IoU against the v5 outline (the outline the seller cut was placed in), size from the outline,
pattern (correlation of the 1.5-6 px band of luminance with the registered seller cut), mean colour dE76 and its chroma part. Writes relight/fidelity.json."""
from rl import *
a=cv2.imread(O+'mb1--v5.png');M=now_masks();CUT=dict(shelfL='shelfL',shelfR='amph',lamp='lamp',pitcher='jug',jar='jar')
CM=dict(shelfL=(28.9,29),shelfR=(25.9,26),pitcher=(24.0,24),jar=(15.0,15),lamp=(None,None))     # drawn height in v5 (collage71/sizes.txt, manifest), card height, cm
allm=np.zeros(a.shape[:2],np.uint8)
for m in M.values(): allm|=m.astype(np.uint8)
bg=cv2.GaussianBlur(cv2.inpaint(a,cv2.dilate(allm,np.ones((7,7),np.uint8))*255,6,cv2.INPAINT_TELEA),(0,0),2);Lbg=lab(bg)
def seg(img,k):
  m=M[k].astype(np.uint8);L=lab(img);d=np.sqrt(((L-Lbg)**2).sum(2));thr={'lamp':14}.get(k,7);s=((d>thr)&(cv2.dilate(m,np.ones((25,25),np.uint8))>0)).astype(np.uint8)
  ys,xs=np.nonzero(m);s[ys.max()+2:]=0                                   # below the base is the surface and its shade, not the object
  s=cv2.morphologyEx(s,cv2.MORPH_OPEN,np.ones((3,3),np.uint8));n,lb=cv2.connectedComponents(s);keep=np.isin(lb,np.unique(lb[(m>0)&(s>0)]))&(s>0)
  cn,_=cv2.findContours(keep.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);g=np.zeros_like(s);cv2.drawContours(g,cn,-1,1,-1);return g>0
def band(x): return cv2.GaussianBlur(x,(0,0),1.5)-cv2.GaussianBlur(x,(0,0),6)
out={}
for name in sys.argv[1:]:
  img=cv2.imread(W+name+'.png') if name!='now' else a;out[name]={}
  for k in OBJ:
    m=M[k];s0=seg(a,k);s=seg(img,k);iou=float((s&s0).sum()/max((s|s0).sum(),1));h0=np.nonzero(s0.any(1))[0];h1=np.nonzero(s.any(1))[0];w0=np.nonzero(s0.any(0))[0];w1=np.nonzero(s.any(0))[0]
    hr=(h1.max()-h1.min()+1)/(h0.max()-h0.min()+1);wr=(w1.max()-w1.min()+1)/(w0.max()-w0.min()+1)
    c=cv2.imread(C71+'cut/'+CUT[k]+'.png',-1);ys,xs=np.nonzero(c[...,3]>128);c=c[ys.min():ys.max()+1,xs.min():xs.max()+1];ys,xs=np.nonzero(m);b=[xs.min(),ys.min(),xs.max()+1,ys.max()+1];p=12
    r=cv2.copyMakeBorder(cv2.resize(c,(b[2]-b[0],b[3]-b[1]),interpolation=cv2.INTER_AREA),p,p,p,p,cv2.BORDER_CONSTANT,value=(0,0,0,0));crop=img[b[1]-p:b[3]+p,b[0]-p:b[2]+p]
    g1=cv2.cvtColor(crop,cv2.COLOR_BGR2GRAY).astype(np.float32);g0=cv2.cvtColor(r[...,:3],cv2.COLOR_BGR2GRAY).astype(np.float32);wm=np.eye(2,3,dtype=np.float32)
    try: _,wm=cv2.findTransformECC(g1,g0,wm,cv2.MOTION_AFFINE,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,200,1e-5),(cv2.erode(r[...,3],np.ones((5,5),np.uint8))>128).astype(np.uint8)*255,5)
    except cv2.error: wm=np.eye(2,3,dtype=np.float32)
    rw=cv2.warpAffine(r,wm,(r.shape[1],r.shape[0]),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP);inn=(cv2.erode((rw[...,3]>128).astype(np.uint8),np.ones((7,7),np.uint8))>0)&(m[b[1]-p:b[3]+p,b[0]-p:b[2]+p])
    gs=cv2.cvtColor(rw[...,:3],cv2.COLOR_BGR2GRAY).astype(np.float32);l0,l1=lab(rw[...,:3])[inn].mean(0),lab(crop)[inn].mean(0)
    out[name][k]=dict(outline_iou=round(iou,3),height_ratio=round(float(hr),3),width_ratio=round(float(wr),3),height_cm=None if CM[k][0] is None else round(CM[k][0]*float(hr),1),card_cm=CM[k][1],
      pattern_corr=round(float(np.corrcoef(band(gs)[inn],band(g1)[inn])[0,1]),3),dE76=round(float(np.linalg.norm(l0-l1)),1),dab=round(float(np.hypot(l0[1]-l1[1],l0[2]-l1[2])),1),dL=round(float(l1[0]-l0[0]),1))
    print(name,k,out[name][k])
json.dump(out,open(W+'fidelity.json','w'),indent=1)
