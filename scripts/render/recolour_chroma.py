"""recolour_chroma.py <src_png> <out_png> <to_hex> (REG1 follow-up, 2026-12-23): recolour a studio still from caramel to natural linen: a chroma matte (the caramel cloth is the only saturated thing on the cream backdrop
and its grey contact shadow), linear-light gain with a soft shoulder, the target hue at the pixel's relative chroma; $0, code only"""
import sys, json, numpy as np, cv2
from PIL import Image
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'assets/renders/tools/wheel')); _a=sys.argv; sys.argv=['x']
import recolour as RC
from common import main_colour, de00
sys.argv=_a
src, out, T_HEX = sys.argv[1], sys.argv[2], sys.argv[3]
im=np.asarray(Image.open(src).convert('RGB')); f=im.astype(np.float32)/255
lab=cv2.cvtColor(f,cv2.COLOR_RGB2Lab)
m=RC.backdrop_mask(f); me=cv2.erode(m.astype(np.uint8),np.ones((7,7),np.uint8)).astype(bool)
C=main_colour(lab,me)
t=np.array([int(T_HEX[i:i+2],16) for i in (1,3,5)],np.float32)[None,None]/255; T=cv2.cvtColor(t,cv2.COLOR_RGB2Lab)[0,0]
chroma=np.hypot(lab[...,1],lab[...,2])
bgc=float(np.percentile(chroma[~cv2.dilate(m.astype(np.uint8),np.ones((15,15),np.uint8)).astype(bool)],99))
lo,hi=bgc+1.5,bgc+10
al=np.clip((chroma-lo)/(hi-lo),0,1); al=al*al*(3-2*al)
al=np.where(cv2.dilate(m.astype(np.uint8),np.ones((5,5),np.uint8)).astype(bool),al,0)
def L2Y(L): return np.where(L>8,((L+16)/116)**3,L/903.3)
def Y2L(Y): return np.where(Y>0.008856,116*np.cbrt(Y)-16,903.3*Y)
k=float(L2Y(T[0])/L2Y(C[0]))
Yn=L2Y(lab[...,0])*k; Yn=np.where(Yn>0.62,0.62+0.16*np.tanh((Yn-0.62)/0.16),Yn)
R=lab.copy(); R[...,0]=Y2L(Yn)
cs=chroma/max(float(np.hypot(*C[1:])),1e-3)
R[...,1:]=T[1:]*np.clip(cs,0.5,1.25)[...,None]
new=lab+al[...,None]*(R-lab)
rgb=np.clip(cv2.cvtColor(new.astype(np.float32),cv2.COLOR_Lab2RGB),0,1)
Image.fromarray((rgb*255+0.5).astype(np.uint8)).save(out)
c1=main_colour(cv2.cvtColor(rgb.astype(np.float32),cv2.COLOR_RGB2Lab),me)
rec=dict(tool='scripts/render/recolour_chroma.py', source_still=src, from_lab=[round(float(v),1) for v in C], to_hex=T_HEX, to_lab=[round(float(v),1) for v in T],
         new_main_lab=[round(float(v),1) for v in c1], de00_main_vs_target=round(float(de00(c1,T)),2), gain_linear=round(k,3), matte=f'chroma smoothstep {lo:.1f}-{hi:.1f} (backdrop p99 {bgc:.1f}) inside the backdrop_mask dilated 5 px',
         product_px=int(m.sum()))
print(json.dumps(rec)); json.dump(rec,open(out.replace('.png','.json'),'w'),indent=1)
