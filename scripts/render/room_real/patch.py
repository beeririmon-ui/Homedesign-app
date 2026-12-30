import sys;sys.path.insert(0,'/tmp/claude-0/s/413234451779/scratchpad/pilot');from gen import *
import numpy as np
def cropto(src,box,name): cv2.imwrite(S+name,cv2.imread(src)[box[1]:box[3],box[0]:box[2]]);return S+name
def back(base,box,gen,out,poly=None,f=22):
  b=cv2.imread(base).astype(np.float32);x0,y0,x1,y1=box;w,h=x1-x0,y1-y0;c=b[y0:y1,x0:x1];g=cv2.resize(cv2.imread(gen),(w,h),interpolation=cv2.INTER_AREA).astype(np.float32)
  m=np.zeros((h,w),np.uint8)
  if poly is not None: cv2.fillPoly(m,[np.int32(poly)-[x0,y0]],255)
  else: m[f*2:-f*2,f*2:-f*2]=255
  G=lambda i:cv2.cvtColor(i.clip(0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY)
  M=np.eye(2,3,dtype=np.float32);out_m=(255-cv2.dilate(m,np.ones((9,9))))
  try:
    cc,M=cv2.findTransformECC(G(c),G(g),M,cv2.MOTION_AFFINE,(3,120,1e-5),out_m if out_m.mean()>25 else None,5)
    if np.abs(M-np.eye(2,3)).max()>25: M=np.eye(2,3,dtype=np.float32);cc='rejected'
    g=cv2.warpAffine(g,M,(w,h),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
  except cv2.error: cc='fail'
  o=out_m>0
  gain=np.clip((c[o].mean(0)+1)/(g[o].mean(0)+1),.85,1.18) if o.sum()>500 else 1
  g=g*gain;a=cv2.GaussianBlur(m,(0,0),f/2).astype(np.float32)[...,None]/255
  b[y0:y1,x0:x1]=c*(1-a)+g*a;cv2.imwrite(S+out,b.clip(0,255).astype(np.uint8));print(out,'ecc',cc,'gain',np.round(gain,2))
