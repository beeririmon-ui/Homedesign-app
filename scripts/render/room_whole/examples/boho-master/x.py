from r6 import *
from sheets import go as sheet
from stack import load_all
from ef import scl
O=load_all();a,b='mb0','mb1'
def L_(f,s,k,pid=None):
    q=O[f,s,pid or opt_(f,s,k)];l=np.zeros((H,W,4),np.float32);x0,y0,x1,y1=q['box'];l[y0:y1,x0:x1]=q['obj'];return l
def on(f,s,base,k=0,pid=None): return collage(base,[L_(f,s,k,pid)])
def solid(l,thr=90):
    m=(l[...,3]>thr).astype(np.uint8);m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((4,4)));n,q,s,_=cv2.connectedComponentsWithStats(m);m=np.isin(q,[i for i in range(1,n) if s[i,4]>150]);l=l.copy();l[...,3]*=cv2.dilate(m.astype(np.uint8),np.ones((3,3)));return l
d=L_(a,'trinket-dish',1);ys,xs=np.where(d[...,3]>128);cx=(xs.min()+xs.max())//2-3
m=d.copy();w=cx-xs.min();m[:,cx:cx+w]=d[:,cx-w:cx][:,::-1];m[:,cx+w:]=0;ty=ys.min();m=scl(m,.86,cx,990,dx=750-cx)
r1=whole(b,P[b],p1,(2100,1050,2720,1530))
q=np.dstack([r1,solid(L_(b,'fixed-rack',0,'magazine-holder'),60)[...,3]*0]);t=shape([[(2195,1212),(2468,1222),(2462,1500),(2200,1470)]])
x0,y0,x1,y1=2185,1205,2475,1505;pp=isnet(P[b][y0:y1,x0:x1]);q[y0:y1,x0:x1,3]=np.clip((pp-.4)/.2,0,1)*255
sheet('X',4,2,[((a,'fixed-rack',0,''),collage(p0,[solid(L_(a,'fixed-rack',0,'magazine-holder'))]),2530,1350,380),((b,'fixed-rack',0,''),collage(p1,[q]),2330,1355,360),((a,'trinket-dish',1,''),collage(E0,[m]),752,950,220),((b,'sill-vase',0,''),on(b,'sill-vase',p1),503,710,260),
 ((b,'planter',0,''),on(b,'planter',p1),2500,1240,420),((a,'framed-art',0,''),collage(p0,[scl(L_(a,'framed-art',0),.96,1363,448)]),1363,450,420),((b,'bedside-sconces',0,'R'),on(b,'bedside-sconces',p1),1935,650,360),((b,'bedside-sconces',2,'R'),on(b,'bedside-sconces',p1,2),1930,630,360)])
