"""our own drawings of the woven plates and the painted plates, in code: the rules of each pattern were written by hand after looking at the SKU"""
import cv2,numpy as np
N=1024; SS=2; BG=(0x8B,0x8A,0x88)
W_=(236,232,222); D_=(38,32,28); O_=(196,74,48)
rng=np.random.default_rng(1)
def adiff(a,b): return np.abs((a-b+180)%360-180)
def s35(r,t,k):
    if r<.35: return O_
    if .50<r<.555: return O_
    ray=min(adiff(t,8+45*i) for i in range(8))
    if r>.955: return O_ if min(adiff(t,30+45*i) for i in range(8))<9 else D_
    w=6.5 if r<.72 else 6.5+(r-.72)/.235*16.5
    return D_ if ray<w else W_
def s30(r,t,k):
    if r<.19: return D_
    c=(1-r)*190
    return D_ if min(adiff(t,148+c),adiff(t,328+c))<(52 if r>.3 else 45) else W_
def s25(r,t,k):
    if r>.28:
        if adiff(t,5)<47 and not(.80<r<.89) and not(.56<r<.66): return D_
        if adiff(t,185)<41:
            if .82<r<.90 and t<190: return W_
            if .52<r<.62 and t>180: return W_
            return O_
    return W_
def s20a(r,t,k): return D_ if r>.32 and min(adiff(t,a) for a in(8,70,133,196,250,308))<10 else W_
def s20b(r,t,k):
    if r>.90 or r<.22: return O_
    if r>.58: return O_ if min(adiff(t,a) for a in(87,190,318))<19 else (W_ if k%2 else D_)
    if r>.47: return O_
    return W_ if k%2 else D_
def basket(fn,rings,base,rim=1.0):
    n=N*SS; R=400*SS; c=n/2; im=np.full((n,n,3),BG,np.float32); yy,xx=np.mgrid[0:n,0:n]; dx,dy=xx-c,yy-c; r=np.hypot(dx,dy)/R; t=np.degrees(np.arctan2(dy,dx))%360
    q=r*rings+t/360; ring=np.floor(q); f=q-ring       # one coil that winds outward
    sh=np.clip(np.sin(np.pi*np.clip(f,0,1)),0,1)**.5
    fib=cv2.GaussianBlur(rng.normal(0,1,(n//2,n//2)).astype(np.float32),(0,0),1.2); fib=cv2.resize(fib,(n,n)); fib/=fib.std()
    col=np.float32(base)[None,None]*(.55+.5*sh[...,None])+fib[...,None]*9; m=r<1.0; im[m]=col[m]
    pitch=2*np.pi*R/ (R/rings*1.02)       # stitch spacing about one coil
    for i in range(0,rings+1):
        cnt=max(5,int(2*np.pi*(i+.5)*.95))
        for k in range(cnt):
            t0=360*k/cnt+(i*17)%360*.1*0+ (i%2)*180/cnt; rr=(i+.5-t0/360)/rings
            if rr<=.01 or rr>1: continue
            cc=fn(min(rr,.999),t0%360,k); a=np.radians(t0); s=.5/rings; sk=.42/max(i+.5,1)*.55
            p=[(c+R*(rr+u*s*1.05)*np.cos(a-u*sk),c+R*(rr+u*s*1.05)*np.sin(a-u*sk)) for u in(-1,0,1)]
            cv2.polylines(im,[np.int32(np.round(np.array(p)*8))],False,tuple(float(v) for v in cc),int(max(3,.26*R/rings*1.0)),cv2.LINE_AA,3)
    im[r>1.004]=BG
    return cv2.resize(im,(N,N),interpolation=cv2.INTER_AREA)
def m25():
    def fn(r,t,k): return None
    n=N*SS; R=400*SS; c=n/2; yy,xx=np.mgrid[0:n,0:n]; dx,dy=xx-c,yy-c; r=np.hypot(dx,dy)/R; t=np.degrees(np.arctan2(dy,dx))%360; rings=22; ring=np.floor(r*rings); f=r*rings-ring
    ph=(t/360*20+ring%2*.12)%1; dark=(ph<(.42+.12*r))&(r>.33)&(r<.965); st=(t/360*np.maximum(8,ring*4.2)+ring%2*.5)%1
    col=np.where(dark[...,None],np.float32([46,43,40]),np.float32([205,172,124]))*(.62+.42*np.sin(np.pi*f)[...,None]**.6*np.clip(np.sin(np.pi*st),0,1)[...,None]**.3)
    im=np.full((n,n,3),BG,np.float32); im[r<1]=col[r<1]; return cv2.resize(im,(N,N),interpolation=cv2.INTER_AREA)
def fringe(im,c,ax0,ax1,n,rgb,seed=0,th=3):
    g=np.random.default_rng(seed)
    for i in range(n):
        a=g.uniform(0,2*np.pi); e=g.uniform(.93,1.0); b=a+g.normal(0,.035); v=g.uniform(.62,1.12)
        p=(c[0]+ax0[0]*np.cos(a),c[1]+ax0[1]*np.sin(a)); q=(c[0]+ax1[0]*e*np.cos(b),c[1]+ax1[1]*e*np.sin(b)); cv2.line(im,tuple(int(x) for x in p),tuple(int(x) for x in q),tuple(float(min(255,x*v)) for x in rgb),th,cv2.LINE_AA)
def m37():
    im=np.full((N,N,3),BG,np.float32); c=(512,512); cv2.circle(im,c,385,(120,92,56),-1); fringe(im,c,(290,290),(405,405),5200,(176,140,90)); cv2.circle(im,c,300,(48,40,34),-1)
    for i in range(24):
        a=i*15; 
        for s in(-1,1):
            p=[c[0]+212*np.cos(np.radians(a)),c[1]+212*np.sin(np.radians(a))]; q=[c[0]+288*np.cos(np.radians(a+s*7.5)),c[1]+288*np.sin(np.radians(a+s*7.5))]; cv2.line(im,tuple(int(v) for v in p),tuple(int(v) for v in q),(160,122,74),5,cv2.LINE_AA)
        p=(int(c[0]+262*np.cos(np.radians(a))),int(c[1]+262*np.sin(np.radians(a)))); cv2.circle(im,p,9,(160,122,74),4,cv2.LINE_AA)
    for i in range(24):
        a=np.radians(i*15+7); p=(c[0]+302*np.cos(a),c[1]+302*np.sin(a)); cv2.ellipse(im,((p[0],p[1]),(40,28),np.degrees(a)),(240,234,222),-1,cv2.LINE_AA)
    cv2.circle(im,c,205,(232,224,214),-1,cv2.LINE_AA); 
    for rr in(196,184,96,60,30): cv2.circle(im,c,rr,(196,184,172),3,cv2.LINE_AA)
    for i in range(16):
        a=np.radians(i*22.5); cv2.circle(im,(int(c[0]+140*np.cos(a)),int(c[1]+140*np.sin(a))),24,(198,186,174),4,cv2.LINE_AA)
    for i in range(24):
        a=np.radians(i*15); cv2.line(im,(int(c[0]+34*np.cos(a)),int(c[1]+34*np.sin(a))),(int(c[0]+92*np.cos(a)),int(c[1]+92*np.sin(a))),(200,188,176),3,cv2.LINE_AA)
    return im
def m55():
    im=np.full((N,N,3),BG,np.float32); c=(512,512); k=850/1.0
    fringe(im,c,(150,210),(360,440),6500,(178,138,84),1,4); fringe(im,c,(90,130),(318,382),5200,(206,168,112),2,4)
    cv2.ellipse(im,(c,(180,336),0),(150,118,78),-1,cv2.LINE_AA)
    for ax,sz,n in(((92,172),15,54),((38,108),13,36)):
        for i in range(n):
            a=2*np.pi*i/n; cv2.circle(im,(int(c[0]+ax[0]*np.cos(a)),int(c[1]+ax[1]*np.sin(a))),sz//2+1,(242,236,224),-1,cv2.LINE_AA)
    return im
def rose():
    im=np.full((N,N,3),BG,np.float32); t=np.linspace(0,2*np.pi,2000); r=400*(.965+.035*np.abs(np.cos(4*(t-np.radians(0))))**.7); p=np.stack([512+r*np.cos(t),512+r*np.sin(t)],1); cv2.fillPoly(im,[np.int32(p*8)],(240,233,222),cv2.LINE_AA,3); cv2.polylines(im,[np.int32(p*8)],True,(214,160,142),4,cv2.LINE_AA,3)
    cv2.circle(im,(512,512),288,(206,122,98),9,cv2.LINE_AA)
    for i in range(8):
        a=np.radians(45*i); x,y=512+338*np.cos(a),512+338*np.sin(a); tx,ty=-np.sin(a),np.cos(a)
        for u,v,s in((14,-4,16),(26,4,14),(16,12,15),(30,-10,12),(22,0,17)): cv2.circle(im,(int(x+tx*u+np.cos(a)*v),int(y+ty*u+np.sin(a)*v)),s,(214,146,120) if s%2 else (198,118,96),-1,cv2.LINE_AA)
        for u,v,s in((-14,2,15),(-8,-12,11),(-24,6,8)): cv2.circle(im,(int(x+tx*u+np.cos(a)*v),int(y+ty*u+np.sin(a)*v)),s,(58,82,62),-1,cv2.LINE_AA)
    return im
def painted():
    im=np.full((N,N,3),BG,np.float32); cv2.circle(im,(512,512),400,(243,239,228),-1,cv2.LINE_AA); cv2.circle(im,(512,512),398,(158,78,42),6,cv2.LINE_AA)
    k=800/580.; X=lambda x,y:(int(112+(x-1308)*k),int(112+(y-670)*k))
    def leaf(x,y,w,h,a,c): cv2.ellipse(im,(X(x,y),(w*k,h*k),a),c,-1,cv2.LINE_AA)
    def stem(P,c=(112,158,96),t=5): cv2.polylines(im,[np.int32([X(*p) for p in P])],False,c,t,cv2.LINE_AA)
    G=(62,140,72); DG=(34,88,48); LG=(140,192,142)
    stem([(1600,1000),(1590,950),(1530,905),(1500,850),(1480,790)],(64,140,74),12); stem([(1590,950),(1620,880),(1640,790)]); stem([(1620,880),(1690,840)]); stem([(1600,960),(1700,965),(1790,960),(1840,920)]); stem([(1500,850),(1420,860)]); stem([(1520,850),(1530,780)]); stem([(1590,990),(1540,1040),(1470,1030)]); stem([(1580,1000),(1540,1060)]); stem([(1470,1110),(1530,1140)])
    for l in((1480,718,32,58,10,G),(1622,774,60,86,-10,DG),(1543,860,36,72,12,G),(1595,838,40,60,-65,G),(1484,905,40,62,40,G),(1522,934,38,56,30,G),(1482,976,42,64,-20,G),(1427,1025,95,62,25,(96,170,104)),(1562,893,30,54,75,G),(1612,952,30,42,15,G),(1558,985,28,40,70,G),(1688,943,34,56,35,DG),(1778,906,34,60,-15,DG),(1846,915,40,66,30,DG),(1816,980,34,54,60,G),(1732,996,40,60,-40,G),(1468,1090,48,70,-40,LG),(1504,1095,32,58,15,(90,168,100)),(1446,1142,72,36,5,LG)): leaf(*l)
    for x,y,w,h,a in((1430,772,38,66,-80),(1398,806,38,66,85),(1370,852,42,62,75),(1407,922,36,72,15),(1534,776,36,66,25),(1554,794,32,52,45),(1700,804,40,60,25),(1728,858,46,62,-70),(1714,888,38,62,-80)): leaf(x,y,w,h,a,(238,150,34) if x<1500 else (222,96,38))
    for x,y,w,h,a in((1586,1102,34,92,8),(1606,1064,34,90,-8),(1648,1036,38,70,-35),(1676,1084,44,94,-60),(1712,1040,40,90,-60),(1740,1092,40,88,30),(1788,1118,40,68,80),(1612,1178,34,72,0),(1664,1152,38,62,-25),(1690,1186,28,92,82),(1556,1194,44,74,0),(1640,1206,32,48,-30)): leaf(x,y,w,h,a,(196,138,94)); [cv2.circle(im,X(x+dx,y+dy),4,(96,50,28),-1,cv2.LINE_AA) for dx,dy in((-5,-14),(5,-4),(-4,8),(5,18))]
    return im
B=dict(S35=basket(s35,20,(150,140,116)),S30=basket(s30,17,(168,146,116)),S25=basket(s25,12,(176,152,114)),S20a=basket(s20a,9,(164,140,110)),S20b=basket(s20b,10,(150,142,118)),M25=m25(),M37=m37(),M55=m55(),C=rose(),P=painted())
for k,v in B.items(): cv2.imwrite(f'guide/{k}.png',np.clip(v,0,255).astype(np.uint8)[...,::-1])
def sheet(n,ks):
    o=np.full((2064,2064,3),255,np.uint8)
    for i,k in enumerate(ks): y,x=divmod(i,2); o[y*1040:y*1040+1024,x*1040:x*1040+1024]=cv2.imread(f'guide/{k}.png')
    cv2.imwrite(f'guide/{n}.png',o)
sheet('sh1',['S35','S30','S25','S20a']); sheet('sh2',['S20b','M25','M37','M55']); 
o=np.full((1024,2064,3),255,np.uint8); o[:,:1024]=cv2.imread('guide/C.png'); o[:,1040:]=cv2.imread('guide/P.png'); cv2.imwrite('guide/sh3.png',o)
a=[cv2.imread(f'guide/sh{i}.png') for i in(1,2)]; q=np.hstack(a); q=np.vstack([q,np.hstack([o,np.full_like(o,255)])]); cv2.imwrite('v/g2.jpg',cv2.resize(q,None,fx=.45,fy=.45,interpolation=cv2.INTER_AREA))

# the bin: a slim tapered body with upright braids, camera 12 degrees above
im=np.full((1024,1024,3),(0xF0,0xE7,0xDB),np.float32); sc=27.; el=np.radians(12); cx=512; top=150; 
def P(u,z):      # u angle on the wall, z height cm
    r=(7.4+2.1*z/28)*sc; return cx+r*np.sin(u), top+ (28-z)*np.cos(el)*sc+ r*np.sin(el)*np.cos(u)
o=[P(u,0) for u in np.linspace(-np.pi/2,np.pi/2,60)]+[P(u,28) for u in np.linspace(np.pi/2,-np.pi/2,60)]
cv2.fillPoly(im,[np.int32(o)],(150,108,62),cv2.LINE_AA)
n=22
for j in range(n):
    u0=-np.pi+2*np.pi*(j+.5)/n
    if abs(u0)>np.pi/2+.1: continue
    for q in range(11):
        z=-1+q*2.75
        for sd in(-1,1):
            w=np.pi/n
            a,b,c_,d=(u0,z),(u0+sd*w*1.0,z+2.2),(u0+sd*w*.8,z+5.2),(u0+sd*w*.12,z+3.)
            pts=np.array([P(np.clip(u,-np.pi/2,np.pi/2),np.clip(zz,0,28)) for u,zz in(a,b,c_,d)]); v=rng.uniform(.86,1.06)
            cv2.fillPoly(im,[np.int32(pts)],tuple(float(min(255,x*v)) for x in (226,190,138)),cv2.LINE_AA); cv2.polylines(im,[np.int32(pts)],True,(140,98,54),2,cv2.LINE_AA)
R=9.5*sc; cv2.ellipse(im,(cx,top),(int(R),int(R*np.sin(el))),0,0,360,(120,84,46),-1,cv2.LINE_AA); cv2.ellipse(im,(cx,top),(int(R),int(R*np.sin(el))),0,0,360,(214,176,122),16,cv2.LINE_AA)
cv2.imwrite('guide/bin.png',im.astype(np.uint8)[...,::-1])
