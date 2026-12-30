from r4 import *
from sheets import go as sheet, put
from stack import load_all
from ef import scl
O=load_all() if __name__=='__main__' else {}
def alpha(f,s,k):
    q=O[f,s,opt_(f,s,k)];m=np.zeros((H,W),np.float32);x0,y0,x1,y1=q['box'];m[y0:y1,x0:x1]=q['obj'][...,3]/255.;return m

def teal(im,f,cover,poly):
    m=shape([poly]).astype(np.float32);m=cv2.GaussianBlur(m,(0,0),1.5)
    for c in cover:m=m*(1-c)
    L=cv2.cvtColor((im.clip(0,255)/255).astype(np.float32),cv2.COLOR_BGR2Lab);t=L.copy();t[...,1]=-14;t[...,2]=-26;t[...,0]*=.8;t=cv2.cvtColor(t,cv2.COLOR_Lab2BGR)*255;return im*(1-m[...,None])+t*m[...,None]
D0=[(800,930),(1900,935),(1990,1010),(2030,1055),(2217,1177),(2312,1293),(2397,1399),(2430,1530),(262,1530),(285,1468),(350,1373),(430,1290),(500,1210),(590,1115),(720,1003)]
D1=[(860,850),(1000,835),(1350,848),(1640,895),(1740,955),(1788,1140),(1600,1230),(1460,1330),(1372,1400),(1370,1530),(1200,1530),(1115,1500),(1090,1405),(960,1340),(850,1290),(895,1230),(895,1210),(700,1170),(480,1115),(285,1070),(350,995),(500,925),(740,890)]
if __name__=='__main__':
    a,b='mb0','mb1'
    t0=teal(E0,a,[alpha(a,'throw',0),alpha(a,'pillowcases',0)],D0);t1=teal(E1,b,[alpha(b,'throw',0),alpha(b,'pillowcases',0),alpha(b,'pouf',0)],D1)
    P1=whole(b,P[b],p1,(0,560,1900,1530));tb=teal(P1,b,[np.maximum(alpha(b,'throw',0),alpha(b,'bench-throw',0)),alpha(b,'pillowcases',0),alpha(b,M['mb0']['wheels']['cushions']['order'][0] and 'cushions',0),alpha(b,'pouf',0)],D1)
    big=lambda im:(1360,800,2720)
    sheet('Q',2,2,[((a,'bedding',1,''),p0,1360,800,2720),((a,'bedding',2,''),p0,1360,800,2720),((b,'bedding',1,''),p1,1360,800,2720),((b,'bedding',2,''),p1,1360,800,2720)])
    sheet('R',2,2,[((a,'throw',0,''),E0,1360,800,2720),((a,'throw',2,''),t0,1360,800,2720),((b,'throw',1,''),t1,1360,800,2720),((b,'throw',2,''),t1,1360,800,2720)])
    # rack in its first size again
    r=whole(a,P[a],E0,(2250,1050,2720,1530));q=O[a,'fixed-rack','magazine-holder']
    c=r[1110:1530,2330:2720];p=isnet(c);d=cv2.GaussianBlur(np.abs(c-E0[1110:1530,2330:2720]).max(2),(0,0),1);m=np.zeros((H,W),np.float32);mm=((p>.7)&(d>12)).astype(np.uint8);mm=cv2.morphologyEx(mm,cv2.MORPH_CLOSE,np.ones((5,5)));m[1110:1530,2330:2720]=mm
    m=cv2.GaussianBlur(m,(0,0),.8)[...,None];rk=E0*(1-m)+r*m
    dl=np.dstack([np.zeros((H,W,3)),np.zeros((H,W))]).astype(np.float32);qd=O[a,'trinket-dish',opt_(a,'trinket-dish',0)];x0,y0,x1,y1=qd['box'];dl[y0:y1,x0:x1]=qd['obj']
    _,T1=cell('E',3,p1);dd=scl(dl,.70,745,990,dx=1048-745,dy=840-990)   # MB1 is farther away: 58 px in MB0 -> about 40 px
    dish=collage(T1,[dd]);am=alpha(b,'bedding',1);dish=np.where((shape([[(900,829),(1000,828),(1130,832),(1130,900),(900,900)]]))[...,None],T1,dish)
    d2=scl(clean_(a) if 0 else np.dstack([O[a,'trinket-dish',opt_(a,'trinket-dish',1)]['obj']])*1.0,1,0,0) if 0 else None
    from sheets import CL
    dd2=put(a,'trinket-dish',1,E0)
    sheet('S',4,2,[((a,'fixed-rack',0,''),rk,2530,1350,380),((b,'fixed-dish',0,''),dish,1040,825,130),((b,'bench-throw',1,''),tb,870,800,1360),((b,'bench-throw',2,''),tb,870,800,1360),((b,'curtains',2,''),put(b,'curtains',2,p1),560,455,815),((a,'trinket-dish',1,''),dd2,752,945,260),((a,'pillowcases',1,''),E0,1372,880,940),((a,'planter',1,''),put(a,'planter',1,p0),2500,1240,400)])
