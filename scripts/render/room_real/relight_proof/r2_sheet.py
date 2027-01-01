"""Round 2 sheet. x2 rows (ledge vases, wall lamp, right table), columns 1 original hero, 2 now (mb1--v5), 3 round-2 result; in the lamp row only, 4 = the model's lamp (rejected by the fidelity gate).
Under them the bed wall of the result at x1 (site size). Digits only."""
from rl import *
h=cv2.imread(F148+'defaults-MB1--v3.webp');a=cv2.imread(O+'mb1--v5.png');r=cv2.imread(W+'r2.png');rb=cv2.imread(W+'r2-lampb.png')
def t(img,q): return cv2.resize(img[q[1]:q[3],q[0]:q[2]],None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
ROWS=[([1240,450,1680,650],[[890,420,1110,620],[1635,420,1855,620]],[a,r]),([1780,370,1980,590],[[1770,320,1970,540]],[a,r,rb]),([1760,740,1990,950],[[1760,735,1990,945]],[a,r])]
g=12;out=[];Wm=0;rows=[]
for q,hq,V in ROWS:
  cells=[np.hstack([t(h,x) for x in hq])]+[t(v,q) for v in V];H=max(c.shape[0] for c in cells);row=[];xs=[];x=0
  for c in cells:
    p=np.full((H,c.shape[1],3),255,np.uint8);p[:c.shape[0]]=c;xs.append(x);x+=c.shape[1]+g;row+=[p,np.full((H,g,3),255,np.uint8)]
  rows.append((np.hstack(row[:-1]),xs))
wall=r[300:1000,1000:2400];Wm=max([x[0].shape[1] for x in rows]+[wall.shape[1]])
for rr,xs in rows:
  bar=np.full((46,Wm,3),255,np.uint8)
  for i,x in enumerate(xs): cv2.putText(bar,str(i+1),(x+8,36),cv2.FONT_HERSHEY_SIMPLEX,1.2,(0,0,0),2,cv2.LINE_AA)
  p=np.full((rr.shape[0],Wm,3),255,np.uint8);p[:,:rr.shape[1]]=rr;out+=[bar,p]
bar=np.full((46,Wm,3),255,np.uint8);cv2.putText(bar,'3',(8,36),cv2.FONT_HERSHEY_SIMPLEX,1.2,(0,0,0),2,cv2.LINE_AA);p=np.full((wall.shape[0],Wm,3),255,np.uint8);p[:,:wall.shape[1]]=wall;out+=[bar,p]
s=np.vstack(out);cv2.imwrite(PM+'relight-proof-r2.jpg',s,[1,92]);print(s.shape);cv2.imwrite(W+'t_sheet.jpg',cv2.resize(s,None,fx=.8,fy=.8,interpolation=cv2.INTER_AREA),[1,85])
