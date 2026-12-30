import cv2,numpy as np
S='/tmp/claude-0/s/413234451779/scratchpad/pilot/';D='assets/renders/room-whole-boho-master-2026-12-30/'
w=cv2.imread(S+'warp.png').astype(np.float32);b=cv2.imread(D+'mb1--v2.png').astype(np.float32)
# tone the warped wall to MB1's plaster
r=(slice(500,900),slice(1960,2090));r2=(slice(300,700),slice(2420,2560))
g=(b[r2].reshape(-1,3).mean(0)/w[r].reshape(-1,3).mean(0));w=np.clip(w*(0.5+0.5*g),0,255)
def poly(p): m=np.zeros(b.shape[:2],np.uint8);cv2.fillPoly(m,[np.int32(p)],255);return cv2.GaussianBlur(m,(0,0),6).astype(np.float32)[...,None]/255
o=b.copy()
# old arch right of the bed and behind the lamp -> plaster taken from the warped wall
pl=np.roll(w,150,axis=1)
m=poly([(1700,120),(2330,120),(2330,900),(2240,1270),(2170,1270),(2060,870),(1700,870)])
lamp=poly([(2085,400),(2255,400),(2310,592),(2168,600),(2168,1200),(2146,1200),(2146,600),(2035,592)])
m=m*(1-lamp);pp=np.full_like(b,0);pp[:]=cv2.GaussianBlur(w[200:900,1950:2090],(0,0),3).mean(1,keepdims=True).repeat(1,1).mean(0) # flat plaster
noise=cv2.resize(w[520:900,1960:2090],(630,1160));pp[110:1270,1700:2330]=noise
o=o*(1-m)+pp*m
m=poly([(912,190),(1700,20),(2030,20),(2030,868),(1790,868),(1790,815),(1700,830),(1660,800),(1090,806),(912,806)])
m*=(1-lamp);ok=(w.sum(2,keepdims=True)>12);o=np.where(ok,o*(1-m)+w*m,o)
cv2.imwrite(S+'guide.png',o.clip(0,255).astype('uint8'));cv2.imwrite(S+'guide-v.jpg',cv2.resize(o.clip(0,255).astype('uint8'),(1500,844)))
