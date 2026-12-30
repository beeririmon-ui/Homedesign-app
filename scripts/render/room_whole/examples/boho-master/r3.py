from lamp import *
import ef
def key(im,box,fn,close=7,mn=400):
    m=np.zeros((H,W),np.uint8);x0,y0,x1,y1=box;L=cv2.cvtColor((im[y0:y1,x0:x1].clip(0,255)/255).astype(np.float32),cv2.COLOR_BGR2Lab);m[y0:y1,x0:x1]=fn(L[...,0],L[...,1],L[...,2]);m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((close,close)));m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3)))
    n,l,s,_=cv2.connectedComponentsWithStats(m);return np.isin(l,[i for i in range(1,n) if s[i,4]>mn])
def whole(f,src,base,b,**k):
    o=base.copy();e=fit(base,load(src) if isinstance(src,str) else src,b,verbose=str(src)[:12] if isinstance(src,str) else '',**k);o[b[1]:b[3],b[0]:b[2]]=e;return o
def warm(q): 
    L=cv2.cvtColor(q/255,cv2.COLOR_BGR2Lab);t=np.clip((9-np.hypot(L[...,1],L[...,2]))/6,0,1);L[...,1]+=3*t;L[...,2]+=7*t;return cv2.cvtColor(L,cv2.COLOR_Lab2BGR)*255
def small():
    f='mb0';_,T1=cell('E',3,p1)
    go(f,'sill-vase',0,('K2',3),p0,[(155,700,305,935)],m=60);go(f,'sill-vase',1,('A',4),p0,[(170,712,295,930)],m=60)
    two(f,'bedside-sconces',0,[('K2',6),('K2',7)],p0,[(610,555,785,725),(1958,555,2125,725)],how='grab',prior=S0[f,0]|S0[f,1],band=3)
    two(f,'bedside-sconces',1,[('A',0),('A',1)],p0,[(585,475,782,756),(1950,475,2148,756)],how='grab',prior=al(f,'bedside-sconces',1),band=5)
    pr=np.zeros((H,W),bool)
    for d,fl in((ef.bbx(f,'bedside-sconces',2,0,1300),False),(ef.bbx(f,'bedside-sconces',2,1300,W),True)): pr|=ef.onto(d,fl)[...,3]>90
    two(f,'bedside-sconces',2,[('H',3),('H',4)],p0,[(600,520,775,760),(1960,520,2135,760)],how='grab',prior=pr,band=7)
    go(f,'framed-art',0,E0,p0,[(1235,312,1495,585)]);go(f,'framed-art',1,('A',5),p0,[(1232,317,1490,595)]);go(f,'framed-art',2,('A',6),p0,[(1095,212,1612,575)])
    go(f,'planter',0,('K2',4),p0,[(2350,1070,2620,1350)]);go(f,'planter',1,('A',7),p0,[(2365,1040,2605,1400)]);go(f,'planter',2,('B',0),p0,[(2370,1135,2605,1360)])
    go(f,'candle-holders',0,('K2',5),p0,[(1935,918,2062,1003),(2058,918,2186,1003)],m=70);go(f,'candle-holders',1,('B',1),p0,[(1975,915,2165,1002)],m=70);go(f,'candle-holders',2,('B',2),p0,[(2012,820,2140,1000)],m=70)
    go(f,'nightstand-tray',0,E0,p0,[(572,955,812,1008)],m=50,rl=dict(lighten=False));go(f,'nightstand-tray',1,('B',3),p0,[(565,950,765,1018)],m=50)
    go(f,'nightstand-vase',0,('K2',0),E0,[(618,805,725,995)],m=80);go(f,'nightstand-vase',1,('E',1),E0,[(613,800,745,1000)],m=80,recol=warm)
    go(f,'trinket-dish',0,('K2',1),E0,[(700,950,790,1000)],m=45);go(f,'trinket-dish',1,('H',6),E0,[(706,935,825,998)],m=45);go(f,'trinket-dish',2,('E',0),E0,[(710,955,798,1000)],m=45)
    q=pickle.load(open('out1.pkl','rb'))
    def rp(f):
        o=q[f,'fixed-rack','magazine-holder'];m=np.zeros((H,W),np.uint8);x0,y0,x1,y1=o['box'];m[y0:y1,x0:x1]=o['obj'][...,3]>60;return m>0
    go(f,'fixed-rack','magazine-holder',('K2',2),E0,[(2425,1228,2690,1500)],how='diff',m=90,thr=13)
    f='mb1'
    go(f,'sill-vase',0,('L',3),p1,[(440,632,560,792)],m=60);go(f,'sill-vase',1,('F',7),p1,[(447,610,556,792)],m=60)
    two(f,'bedside-sconces',0,[('L',6),('L',7)],p1,[(980,585,1105,715),(1865,575,2020,735)],how='grab',prior=S0[f,0]|S0[f,1],band=3)
    two(f,'bedside-sconces',1,[('C',0),('C',1)],p1,[(970,565,1105,730),(1842,540,2020,758)],how='grab',prior=al(f,'bedside-sconces',1),band=5)
    two(f,'bedside-sconces',2,[('C',2),('C',3)],p1,[(975,515,1106,700),(1845,505,2008,732)],how='grab',prior=al(f,'bedside-sconces',2),band=6)
    go(f,'framed-art',0,E1,p1,[(1298,312,1520,548)]);go(f,'framed-art',1,('C',5),p1,[(1290,315,1515,555)]);go(f,'framed-art',2,('C',6),p1,[(1195,190,1640,520)])
    go(f,'planter',0,('L',4),p1,[(2360,1090,2640,1405)]);go(f,'planter',1,('C',7),p1,[(2385,1045,2640,1440)]);go(f,'planter',2,('D',0),p1,[(2355,1155,2635,1425)])
    go(f,'candle-holders',0,('L',5),p1,[(1795,846,1901,926),(1898,846,2006,926)],m=70);go(f,'candle-holders',1,('D',1),p1,[(1828,852,1980,926)],m=70);go(f,'candle-holders',2,('F',6),p1,[(1846,755,1956,933)],m=70)
    go(f,'nightstand-tray',0,('E',3),p1,[(872,803,1058,856)],m=40);go(f,'nightstand-tray',1,('D',3),p1,[(882,805,1042,850)],m=40,poly=[(870,800),(1026,800),(1026,838),(980,838),(960,860),(870,860)])
    go(f,'nightstand-vase',0,('L',0,T1),T1,[(928,710,1007,848)],m=60);go(f,'nightstand-vase',1,('E',2,T1),T1,[(922,708,1015,848)],m=60,recol=warm)
    dm=shape([[(1019,826),(1024,821),(1045,819),(1066,821),(1071,826),(1070,836),(1021,836)]])
    go(f,'fixed-dish','trinket-dish',('L',1,T1),T1,[(1008,808,1084,846)],m=40,how='grab',prior=dm,band=2)
    go(f,'pouf',0,('fix',5,P[f]),p1,[(1575,1085,1990,1430)],m=80,rl=dict(lighten=False,near=4,far=12));go(f,'pouf',1,('B',6),p1,[(1590,1110,1970,1420)]);go(f,'pouf',2,('B',7),p1,[(1638,1195,1945,1422)])
    go(f,'fixed-rack','magazine-holder',('L',2),E1,[(2195,1205,2465,1505)],how='diff',m=90,thr=13)
def textiles():
    PB=S+'pbm/'
    f='mb0';b=(880,690,1840,1010);red=lambda L,a,b:(a>22)&(L<80)
    pk=key(E0,(930,740,1810,935),red)
    bxp=(860,680,1860,965);sk=key(E0,(300,960,2400,1530),lambda L,a,b:a<-4)
    m2=whole(f,'r-mb0-m2.png',E0,(850,640,1870,1010));_,F=cell('F',3,E0)
    for k,C in((0,E0),(1,m2),(2,F)): item(f,'pillowcases',opt_(f,'pillowcases',k),C,p0,[(925,735,1815,940)],bxp,how='grab',prior=pk,band=6,fade=50,z=Z['pillowcases'],rl=dict(lighten=False,near=3,far=10))
    for k in(1,2):
        for q in('dark','light'): OUT[f,'pillowcases',opt_(f,'pillowcases',k)][q]=OUT[f,'pillowcases',opt_(f,'pillowcases',0)][q]
    for k in range(4):
        C=whole(f,PB+f'fin-mb0-{k}.png',E0,(1000,680,1720,1060));item(f,'cushions',opt_(f,'cushions',k),C,E0,[(1190,745,1570,1000)],(1080,690,1690,1050),fade=70,z=Z['cushions'],rl=dict(near=3,far=10,dead=.025))
    g=key(E0,(380,1000,2400,1530),lambda L,a,b:(a<-5)&(b>5),close=9)
    fb=(330,960,2400,1500)
    for k,C in((0,E0),(1,cell('W0',1,E0)[1]),(2,cell('W0',0,E0)[1])):
        item(f,'throw',opt_(f,'throw',k),C,p0,[(380,1000,2350,1470)],fb,how='grab',prior=g,band=9,fade=50,z=Z['throw'],rl=dict(lighten=False,near=5,far=16,dead=.04))
        if k:
            for q in('dark','light'): OUT[f,'throw',opt_(f,'throw',k)][q]=OUT[f,'throw',opt_(f,'throw',0)][q]
    s_=lambda L:[(int(x*1.0559),int(y*1.0559)) for x,y in L]
    for k,i in((1,2),(2,3)): patch(f,'bedding',opt_(f,'bedding',k),cell('W0',i,p0)[1],(200,900,2520,1530),[(800,934),(1880,934)]+s_([(1870,945),(1925,1000),(2100,1115),(2190,1225),(2270,1325),(2325,1449),(225,1449),(250,1390),(310,1300),(380,1222),(450,1130),(545,1050),(680,950)]),z=Z['bedding'])
    for k,C in((0,E0),(1,cell('E',6,E0)[1])): patch(f,'curtains',opt_(f,'curtains',k),C,(0,0,420,640),[(-20,-20),(345,-20),(388,60),(388,612),(185,612),(185,520),(-20,508)],5,z=Z['curtains'])
    go(f,'curtains',2,('E',7),p0,[(340,0,560,1225)],m=70,how='grab',prior=al(f,'curtains',2),band=5)
    f='mb1'
    h=[cell('H',i,p1)[1] for i in range(3)];pk=key(h[0],(1100,690,1730,935),red);bxp=(1070,660,1760,960)
    for k in range(3): item(f,'pillowcases',opt_(f,'pillowcases',k),h[k],p1,[(1100,690,1730,940)],bxp,how='grab',prior=pk,band=6,fade=40,z=Z['pillowcases'],rl=dict(lighten=False,near=3,far=10))
    for k in(1,2):
        for q in('dark','light'): OUT[f,'pillowcases',opt_(f,'pillowcases',k)][q]=OUT[f,'pillowcases',opt_(f,'pillowcases',0)][q]
    P1=whole(f,P[f],p1,(0,560,1900,1530));ju=whole(f,PB+'fin-mb1-1.png',p1,(1000,560,1900,1100))
    M0=M['mb0']['wheels']['cushions']['order']
    for o,C in((M0[0],P1),(M0[3],ju),(M0[1],cell('F',4,p1)[1]),(M0[2],cell('F',5,p1)[1])): item(f,'cushions',o,C,h[0],[(1200,690,1530,905)],(1090,640,1680,960),fade=70,z=Z['cushions'],rl=dict(near=3,far=10,dead=.025))
    g=key(E1,(330,880,1520,1420),lambda L,a,b:(a<-4)&(b>4),close=9);m2=whole(f,'r-mb1-m2.png',E1,(300,840,1560,1460))
    for k,C in((0,E1),(1,m2),(2,cell('W1',0,E1)[1])):
        item(f,'throw',opt_(f,'throw',k),C,p1,[(320,870,1530,1430)],(270,830,1600,1480),how='grab',prior=g,band=9,fade=50,z=Z['throw'],rl=dict(lighten=False,near=5,far=16,dead=.04))
        if k:
            for q in('dark','light'): OUT[f,'throw',opt_(f,'throw',k)][q]=OUT[f,'throw',opt_(f,'throw',0)][q]
    y=key(P1,(190,930,1450,1510),lambda L,a,b:(b>24)&(b>a*1.15)&(a>1),close=9)
    for k,C in((0,P1),(1,cell('W1',1,P1)[1]),(2,cell('F',2,P1)[1])):
        item(f,'bench-throw',opt_(f,'bench-throw',k),C,E1,[(180,920,1480,1520)],(120,860,1540,1530),how='grab',prior=y,band=5 if k==0 else 16,fade=50,z=Z['bench-throw'],rl=dict(lighten=False,near=5,far=16,dead=.05))
        if k:
            for q in('dark','light'): OUT[f,'bench-throw',opt_(f,'bench-throw',k)][q]=OUT[f,'bench-throw',opt_(f,'bench-throw',0)][q]
    for k,i in((1,2),(2,3)): patch(f,'bedding',opt_(f,'bedding',k),cell('W1',i,p1)[1],(230,800,1830,1530),s_([(850,802),(970,776),(1300,790),(1560,838),(1655,890),(1715,1085),(1705,1120),(1510,1245),(1330,1345),(1320,1460),(1010,1460),(1000,1330),(790,1240),(800,1190),(850,1130),(560,1070),(255,1022),(330,930),(480,860),(700,840)]),z=Z['bedding'])
    for k,C in((0,E1),(1,cell('F',0,E1)[1])): patch(f,'curtains',opt_(f,'curtains',k),C,(230,0,720,540),[(253,-20),(560,-20),(694,85),(694,462),(645,512),(600,512),(588,442),(253,402)],5,z=Z['curtains'])
    go(f,'curtains',2,('F',1),p1,[(460,0,860,900)],m=60,how='grab',prior=al(f,'curtains',2),band=6)
if __name__=='__main__':
    n=sys.argv[1];globals()[n]();pickle.dump(OUT,open(f'o-{n}.pkl','wb'))
