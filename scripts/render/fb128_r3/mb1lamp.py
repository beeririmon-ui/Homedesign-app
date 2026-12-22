"""mb1lamp.py: MB1 d-right (QA: a grey unlit shade, a hard cream glow box behind the tripod and a box edge left of the shade),
in code: the shade as its outline (hand polygon on the cut), its holes and the dark rail notch inpainted from the shade itself;
the tripod legs by their wood colour, thin parts only (no wall blobs); the old glow box dropped; then lit (wheel_fb128_lamp.light)."""
import sys,os,json,cv2,numpy as np
import os
SCR = os.environ['HD_SCRATCH']  # the FB128 scratch (images stay out of the repo)
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import wheel_fb128 as W, wheel_fb128_lamp as LAMP
c=W.load_cfg(f'{SCR}/fb128/MB1/cfg.json'); sid='d-right'; d=W.sdir(c,sid)
S=cv2.imread(d+'/qa1/shadow.png',-1)
Lc=cv2.imread(d+'/layer.cut.png',-1)
lab=W.lab(Lc[...,:3]); a=Lc[...,3]/255
POLY=[[2177,392],[2336,392],[2338,760],[2177,762]]
shade=np.zeros(a.shape,np.uint8); cv2.fillPoly(shade,[np.array(POLY,np.int32)],1)
med=cv2.medianBlur(np.clip(lab[...,0]*2.55,0,255).astype(np.uint8),31).astype(np.float32)/2.55
bad=((shade>0)&((a<0.6)|(med-lab[...,0]>6))).astype(np.uint8)
NOTCH=[2278,432,2340,508]   # the rail drawn through the shade (a dark notch): inpainted by hand box
nb=np.zeros_like(bad); nb[NOTCH[1]:NOTCH[3],NOTCH[0]:NOTCH[2]]=1
sm=np.median(lab[(shade>0)&(a>0.8)&(nb==0),0])
bad|=(nb&(np.abs(lab[...,0]-sm)>3).astype(np.uint8))
bad=cv2.dilate(bad,np.ones((5,5),np.uint8))&shade
rgb=cv2.inpaint(np.ascontiguousarray(Lc[...,:3]),bad,9,cv2.INPAINT_TELEA)
Lo=Lc.copy(); Lo[...,:3]=np.where(bad[...,None]>0,rgb,Lc[...,:3])
# the tripod: the cut's own alpha below the shade, minus the cream glow box (bright, flat) the edit drew behind it
tri=np.zeros(a.shape,np.uint8); tri[755:1170,2140:2390]=1
gm=cv2.GaussianBlur(lab[...,0],(0,0),1.5); gy,gx=np.gradient(gm); flat=np.hypot(gx,gy)<1.2
box_=(lab[...,0]>79)&flat
box_=cv2.morphologyEx(box_.astype(np.uint8),cv2.MORPH_OPEN,np.ones((7,7),np.uint8))
box_=cv2.dilate(box_,np.ones((3,3),np.uint8))
leg=(tri&(a>0.5).astype(np.uint8)&(1-box_)).astype(np.uint8)
hue=np.degrees(np.arctan2(lab[...,2],lab[...,1]))%360; ch=np.hypot(lab[...,1],lab[...,2])
leg&=((hue>40)&(hue<105)&(ch>7)).astype(np.uint8)
leg=cv2.morphologyEx(leg,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
n,lb,st,_=cv2.connectedComponentsWithStats(leg); leg=np.isin(lb,[i for i in range(1,n) if st[i,4]>=150]).astype(np.uint8)
hub=np.zeros_like(leg); hub[755:800,2190:2330]=((a[755:800,2190:2330]>0.5)).astype(np.uint8)   # the stand's top hub under the shade
m=shade|leg|hub
m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
soft=np.clip(cv2.GaussianBlur(m.astype(np.float32),(0,0),0.8)*1.2,0,1)
Lo[...,3]=np.clip(soft*255+0.5,0,255).astype(np.uint8)
dist=cv2.distanceTransform(1-m,cv2.DIST_L2,5)
S2=np.clip(255-(255-S.astype(np.float32))*np.clip(1-(dist-20)/20,0,1),0,255).astype(np.uint8)
rgba=cv2.cvtColor(Lo,cv2.COLOR_BGRA2RGBA)
J=dict(c['steps'][sid].get('lamp') or {}, kind='floor'); J.setdefault('strength',0.28)
rec=LAMP.light(c,sid,rgba,S2,J)
cv2.imwrite(d+'/shadow.png',S2)
json.dump(dict(step=sid,how=__doc__,shade_polygon=POLY,inpainted_px=int(bad.sum()),leg_px=int(leg.sum()),lamp=rec,alpha_px=int((Lo[...,3]>0).sum())),open(d+'/postfix.json','w'),indent=1,default=str)
