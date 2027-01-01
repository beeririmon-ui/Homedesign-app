"""FB175 relight proof, mediterranean master MB1 (2027-01-01). Shared paths, masks and the measurements."""
import sys,os,json,cv2
import numpy as np
R='/home/user/homedesign-app/';SC='/tmp/claude-0/s/413234451779/scratchpad/';C71=SC+'collage71/';PM=C71+'paint-med/';W=PM+'relight/'
O=R+'assets/renders/room-real-med-master-2027-01-01/';F148=R+'assets/renders/fb148-2026-12-25/mediterranean-master/'
OBJ=['shelfL','shelfR','lamp','pitcher','jar']
HERO=dict(shelfL='shelf-vase-left/shelf-vase-left-cj-rustic-pottery-20x31',shelfR='shelf-vase-right/nightstand-vase-cj-unglazed-white-amphora-26',
          lamp='bedside-sconces/wall-sconce-aliexpress-handwoven-rattan-wall-lamp-915640',carafe='bedside-carafe/open-shelf-ceramics-cj-patina-clay-pitcher-and-jar')
def lab(bgr): return cv2.cvtColor(bgr.astype(np.float32)/255,cv2.COLOR_BGR2LAB)
def now_masks():
  M=dict(np.load(W+'masks-now.npz'));return {k:(M[k]>0) for k in OBJ}
def measure(img,m,others):
  "object vs its surroundings. img BGR uint8, m bool mask, others = bool mask of every other object (kept out of the wall ring)"
  L=lab(img);l=L[...,0];g=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.float32);mu=m.astype(np.uint8)
  ys,xs=np.nonzero(m);x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max();w=x1-x0+1
  inner=cv2.erode(mu,np.ones((7,7),np.uint8))>0
  ring=(cv2.dilate(mu,np.ones((81,81),np.uint8))>0)&~(cv2.dilate(mu,np.ones((13,13),np.uint8))>0)&~(cv2.dilate(others.astype(np.uint8),np.ones((13,13),np.uint8))>0)
  ring&=(np.arange(img.shape[0])[:,None]<y1-4)           # the wall beside the object, not the surface under it
  # 1. edge width: luminance profile across the contour, 10-90 % rise
  d=cv2.distanceTransform(mu,cv2.DIST_L2,5)-cv2.distanceTransform(1-mu,cv2.DIST_L2,5);d=cv2.GaussianBlur(d,(0,0),2)
  gx=cv2.Sobel(d,cv2.CV_32F,1,0,ksize=3);gy=cv2.Sobel(d,cv2.CV_32F,0,1,ksize=3)
  cn,_=cv2.findContours(mu,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);pts=max(cn,key=len)[:,0,:];t=np.arange(-9,9.01,.25);ws=[];side=[]
  for (px,py) in pts[::2]:
    if py>y1-6: continue                                  # the base meets the surface, not the wall
    n=np.array([gx[py,px],gy[py,px]]);k=np.hypot(*n)
    if k<1e-3: continue
    n=-n/k                                                # points outwards
    prof=cv2.remap(l,(px+t*n[0]).astype(np.float32)[None],(py+t*n[1]).astype(np.float32)[None],cv2.INTER_LINEAR)[0]
    gr=np.gradient(cv2.GaussianBlur(prof[None],(0,0),1.0)[0],.25);c=len(t)//2;i=c-10+int(np.argmax(np.abs(gr[c-10:c+11])))   # steepest point within 2.5 px of the contour
    a,b=np.median(prof[max(i-16,0):max(i-8,1)]),np.median(prof[i+8:i+16])      # the levels 2-4 px each side of it
    if abs(b-a)<6 or abs(gr[i])<1e-3: continue
    ws.append(min(abs(b-a)/abs(gr[i])*.8,12))            # width of the step = contrast / peak slope; x0.8 = its 10-90 % part
  # 2. sharpness and grain
  lap=cv2.Laplacian(g,cv2.CV_32F,ksize=3);hp=g-cv2.GaussianBlur(g,(0,0),1.0)
  sh_o,sh_w=float(lap[inner].var()),float(lap[ring].var());gr_o,gr_w=1.4826*float(np.median(np.abs(hp[inner]))),1.4826*float(np.median(np.abs(hp[ring])))
  # 3. window side (left in MB1) against far side, same rows, inside the object
  lo=cv2.GaussianBlur(l*mu,(0,0),w*.08)/np.maximum(cv2.GaussianBlur(mu.astype(np.float32),(0,0),w*.08),1e-3)   # the form shading without the pattern
  X=np.arange(img.shape[1])[None,:];lf=inner&(X<x0+w*.33);rt=inner&(X>x1-w*.33);l=lo
  # 4. colour against the wall
  ob,wl=L[inner].mean(0),L[ring].mean(0)
  return dict(edge_px=round(float(np.median(ws)),2) if ws else None,edge_n=len(ws),lapvar_obj=round(sh_o,1),lapvar_wall=round(sh_w,1),grain_obj=round(gr_o,2),grain_wall=round(gr_w,2),
    dL_window_minus_far=round(float(l[lf].mean()-l[rt].mean()),1),L_obj=round(float(ob[0]),1),L_wall=round(float(wl[0]),1),a_obj=round(float(ob[1]),1),b_obj=round(float(ob[2]),1),a_wall=round(float(wl[1]),1),b_wall=round(float(wl[2]),1))
