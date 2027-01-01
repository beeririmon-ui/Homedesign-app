"""Round 2, MB1 before the shutter. Base mb1--v3.
shelf=<take>: only the surroundings of the white amphora (80 px) come from the take; the left vase and its wall stay.
rightw=<take>: the take is used on the table top only (plane Z 0.546); the wall of mb1--v3 stays.
The grey arc under the white amphora could not be removed in code (three tries: shading carried in, shading of the ledge below, clone of the ledge below;
each left a visible slab, because the empty-room plate has its own joint line there): it is repainted.
usage: r2_mb1.py shelf=r2-1 rightw=r2-1"""
from sp import *
import back
v3=cv2.imread(O+'mb1--v3.png').astype(np.float32);v2=cv2.imread(O+'mb1--v2.png');M=dict(np.load(S+'mb1-masks.npz'));b=v3.copy();c1=geo2.Cam.load('MB1','mediterranean')
for a in sys.argv[1:]:
  z,t=a.split('=');n=b.copy()
  if z=='shelf': back.NEAR['shelf']=dict(shelfR=80)
  back.back(n,z,f'{S}{z}-{t}.png',M)
  if z=='rightw':
    tp=np.zeros(b.shape[:2],np.uint8);cv2.fillPoly(tp,[np.int32(np.round(c1.px(np.array([(.12,17.665,.546),(.84,17.665,.546),(.84,18.2,.546),(.12,18.2,.546)]))))],255)
    tp=cv2.GaussianBlur(tp,(0,0),2.5).astype(np.float32)[...,None]/255;n=b*(1-tp)+n*tp
  b=n
prod=np.zeros(b.shape[:2],np.uint8)
for k in M: prod|=M[k]
prod=cv2.erode(prod,np.ones((3,3),np.uint8));pmf=cv2.GaussianBlur(prod,(0,0),.7).astype(np.float32)[...,None]/255;b=b*(1-pmf)+v2*pmf;b8=b.clip(0,255).astype(np.uint8);b8[prod>127]=v2[prod>127];cv2.imwrite(S+'r2-mb1-b.png',b8)
for n,q in dict(rightw=[1690,700,2100,970],shelf=[1190,420,1790,680]).items(): cv2.imwrite(S+f'x2-r2-{n}.jpg',cv2.resize(np.vstack([v3[q[1]:q[3],q[0]:q[2]].astype(np.uint8),b8[q[1]:q[3],q[0]:q[2]]]),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC),[1,90])
