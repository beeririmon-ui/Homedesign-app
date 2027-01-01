"""The owner's sheet at x2. Rows = zones (ledge vases, right wall lamp, right bedside table); columns 1-5 = original hero, now (mb1--v5), A, B (take 2), C. Digits only."""
from rl import *
h=cv2.imread(F148+'defaults-MB1--v3.webp');V=[cv2.imread(O+'mb1--v5.png')]+[cv2.imread(W+n+'.png') for n in ('a','b2','c')]
def t(img,q): return cv2.resize(img[q[1]:q[3],q[0]:q[2]],None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
ROWS=[([1240,450,1680,650],[[890,420,1110,620],[1635,420,1855,620]]),([1780,370,1980,590],[[1770,320,1970,540]]),([1760,740,1990,950],[[1760,735,1990,945]])]
g=12;rows=[]
for q,hq in ROWS:
  cells=[np.hstack([t(h,x) for x in hq])]+[t(v,q) for v in V];H=max(c.shape[0] for c in cells);Wc=max(c.shape[1] for c in cells);row=[]
  for c in cells:
    p=np.full((H,Wc,3),255,np.uint8);p[:c.shape[0],:c.shape[1]]=c;row+=[p,np.full((H,g,3),255,np.uint8)]
  rows.append(np.hstack(row[:-1]))
Wm=max(r.shape[1] for r in rows);out=[]
for r in rows:
  n=5;cw=(r.shape[1]-g*(n-1))//n;bar=np.full((46,Wm,3),255,np.uint8)
  for i in range(n): cv2.putText(bar,str(i+1),(i*(cw+g)+8,36),cv2.FONT_HERSHEY_SIMPLEX,1.2,(0,0,0),2,cv2.LINE_AA)
  p=np.full((r.shape[0],Wm,3),255,np.uint8);p[:,:r.shape[1]]=r;out+=[bar,p]
s=np.vstack(out);cv2.imwrite(PM+'relight-proof.jpg',s,[1,92]);print(s.shape)
for i,r in enumerate(rows): cv2.imwrite(W+f't_row{i}.jpg',r,[1,88])
