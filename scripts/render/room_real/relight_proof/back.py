"""A take back into the frame: resize to the crop, ECC (affine) on the parts outside the objects, tone match outside the objects (low frequency, within +-18 %),
then only the objects return, each with a soft patch. python3.12 back.py <take.png> <x0,y0,x1,y1> <out.png> [objects] [grow_px]"""
from rl import *
def back(take,q,base,objs,grow=9,fe=3.0):
  b=cv2.imread(take);M=now_masks();w,h=q[2]-q[0],q[3]-q[1];b=cv2.resize(b,(w,h),interpolation=cv2.INTER_AREA).astype(np.float32);c=base[q[1]:q[3],q[0]:q[2]].astype(np.float32)
  allm=np.zeros(base.shape[:2],np.uint8)
  for m in M.values(): allm|=m.astype(np.uint8)
  om=cv2.dilate(allm[q[1]:q[3],q[0]:q[2]],np.ones((31,31),np.uint8));free=(om==0).astype(np.uint8)*255
  g0=cv2.cvtColor(c.astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32);g1=cv2.cvtColor(b.astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32);wm=np.eye(2,3,dtype=np.float32)
  cc,wm=cv2.findTransformECC(g0,g1,wm,cv2.MOTION_AFFINE,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,300,1e-6),free,5)
  b=cv2.warpAffine(b,wm,(w,h),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REFLECT)
  f=(free>0).astype(np.float32)[...,None];sg=40;tone=np.clip(cv2.GaussianBlur(c*f,(0,0),sg)/np.maximum(cv2.GaussianBlur(b*f,(0,0),sg),1e-3),.82,1.18);b=(b*tone).clip(0,255)
  full=base.astype(np.float32).copy();reg=base.astype(np.float32).copy();reg[q[1]:q[3],q[0]:q[2]]=b
  A=np.zeros(base.shape[:2],np.float32)
  for k in objs: A=np.maximum(A,cv2.GaussianBlur((cv2.dilate(M[k].astype(np.uint8),np.ones((2*grow+1,2*grow+1),np.uint8))>0).astype(np.float32),(0,0),fe))
  out=(reg*A[...,None]+full*(1-A[...,None])).clip(0,255).astype(np.uint8)
  d=np.abs(b-c).mean(2);info=dict(ecc=round(float(cc),4),shift=[round(float(wm[0,2]),2),round(float(wm[1,2]),2)],scale=[round(float(wm[0,0]),4),round(float(wm[1,1]),4)],diff_outside_objects_mean=round(float(d[free>0].mean()),2))
  return out,reg.clip(0,255).astype(np.uint8),info
if __name__=='__main__':
  take,q,o=sys.argv[1],[int(x) for x in sys.argv[2].split(',')],sys.argv[3];objs=sys.argv[4].split(',') if len(sys.argv)>4 else OBJ;grow=int(sys.argv[5]) if len(sys.argv)>5 else 9
  out,reg,info=back(take,q,cv2.imread(O+'mb1--v5.png'),objs,grow);cv2.imwrite(o,out);cv2.imwrite(o.replace('.png','-reg.png'),reg[q[1]:q[3],q[0]:q[2]]);print(info)
