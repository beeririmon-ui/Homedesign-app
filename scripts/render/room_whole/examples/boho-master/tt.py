from r5 import *
from sheets import go as sheet, put
from stack import load_all
from ef import scl
O=load_all();a,b='mb0','mb1'
def L_(f,s,k,pid=None):
    q=O[f,s,pid or opt_(f,s,k)];l=np.zeros((H,W,4),np.float32);x0,y0,x1,y1=q['box'];l[y0:y1,x0:x1]=q['obj'];return l
_,T1=cell('E',3,p1)
dl=L_(b,'fixed-dish',0,'trinket-dish');dd=scl(dl,.75,1040,838,dx=6)
nv=lambda f,l:l
sheet('T',4,2,[((b,'fixed-dish',0,''),collage(T1,[dd]),1045,815,150),((b,'planter',1,''),put(b,'planter',1,p1),2500,1250,430),((a,'nightstand-vase',1,''),collage(E0,[L_(a,'nightstand-vase',1)]),690,900,260),((b,'nightstand-vase',1,''),collage(T1,[L_(b,'nightstand-vase',1)]),975,780,240),
 ((b,'framed-art',0,''),collage(p1,[scl(L_(b,'framed-art',0),.87,1410,434)]),1410,450,400),((b,'framed-art',1,''),collage(p1,[scl(L_(b,'framed-art',1),.83,1408,434)]),1410,450,400),((a,'candle-holders',0,''),collage(p0,[scl(L_(a,'candle-holders',0),.87,2062,1000)]),2062,955,300),((a,'sill-vase',1,''),put(a,'sill-vase',1,p0),240,820,340)])
