from r4 import *
N=dict(sat=.15)
def fix_small():
    f='mb0'
    two(f,'bedside-sconces',0,[('K2',6),('K2',7)],p0,[(610,555,785,725),(1958,555,2110,725)],how='grab',prior=S0[f,0]|S0[f,1],band=3,m=95)
    pr=np.zeros((H,W),bool)
    for d,fl in((ef.bbx(f,'bedside-sconces',2,0,1300),False),(ef.bbx(f,'bedside-sconces',2,1300,W),True)): pr|=ef.onto(d,fl)[...,3]>90
    two(f,'bedside-sconces',1,[('A',0),('A',1)],p0,[(585,475,782,756),(1950,475,2148,756)],how='grab',prior=al(f,'bedside-sconces',1),band=5,thin=True)
    two(f,'bedside-sconces',2,[('H',3),('H',4)],p0,[(600,520,775,760),(1960,520,2135,760)],how='grab',prior=pr,band=7,thin=True)
    go(f,'fixed-rack','magazine-holder',('S',0),E0,[(2395,1185,2712,1505)],how='diff',m=70,thr=13)
    go(f,'trinket-dish',1,('S',5),E0,[(700,930,850,1005)],m=40);go(f,'planter',1,('S',7),p0,[(2365,1040,2605,1400)])
    f='mb1'
    two(f,'bedside-sconces',1,[('C',0),('C',1)],p1,[(970,565,1105,730),(1842,540,2020,758)],how='grab',prior=al(f,'bedside-sconces',1),band=5,thin=True)
    two(f,'bedside-sconces',2,[('C',2),('C',3)],p1,[(975,515,1106,700),(1845,505,2008,732)],how='grab',prior=al(f,'bedside-sconces',2),band=6,thin=True)
    go(f,'curtains',2,('S',4),p1,[(460,0,860,911)],m=60,how='grab',prior=al(f,'curtains',2),band=8)
    C=cell('F',0,E1)[1];C[0:7]=C[7:8];patch(f,'curtains',opt_(f,'curtains',1),C,(230,0,720,540),[(253,-20),(560,-20),(694,85),(694,462),(645,512),(600,512),(588,442),(253,402)],5,z=Z['curtains'])
    go(f,'pouf',0,('fix',5,P[f]),p1,[(1575,1085,1990,1430)],m=80,rl=dict(lighten=False,near=4,far=12,sat=.3))
def fix_bed0():
    PB=S+'pbm/';f='mb0';pk=shape([PA,PB_]);F=cell('F',3,E0)[1]
    for k,C in((0,E0),(1,cell('S',6,E0)[1]),(2,F)): item(f,'pillowcases',opt_(f,'pillowcases',k),C,p0,[(925,735,1815,940)],(860,680,1860,985),how='grab',prior=pk,band=7,fade=45,z=Z['pillowcases'],rl=dict(lighten=False,near=3,far=10,**N))
    share(f,'pillowcases')
    for k in range(4):
        C=whole(f,PB+f'fin-mb0-{k}.png',E0,(1000,680,1720,1060));item(f,'cushions',opt_(f,'cushions',k),C,E0,[(1190,745,1570,1000)],(1080,690,1690,1050),fade=70,z=Z['cushions'],rl=dict(near=3,far=10,dead=.025,sat=0,top=1.08))
    for k,C in((0,cell('R',0,E0)[1]),(1,cell('W0',1,E0)[1]),(2,cell('R',1,E0)[1])): item(f,'throw',opt_(f,'throw',k),C,p0,[(380,1000,2350,1490)],(330,960,2400,1530),how='grab',prior=shape([T0]),band=13,fade=50,z=Z['throw'],rl=dict(lighten=False,near=5,far=16,dead=.04,sat=0))
    share(f,'throw')
    s_=lambda L:[(int(x*1.0559),int(y*1.0559)) for x,y in L]
    for k,i in((1,0),(2,1)): patch(f,'bedding',opt_(f,'bedding',k),cell('Q',i,p0)[1],(200,880,2520,1530),[(860,908),(1810,908)]+s_([(1850,935),(1925,1000),(2100,1115),(2190,1225),(2270,1325),(2325,1469),(225,1469),(250,1390),(310,1300),(380,1222),(450,1130),(545,1050),(680,950),(760,885)]),z=Z['bedding'])
def fix_bed1():
    PB=S+'pbm/';f='mb1';h=[cell('H',i,p1)[1] for i in range(3)];red=lambda L,a,b:(a>22)&(L<80)
    pk=key(h[0],(1100,690,1730,935),red,close=9).astype(np.uint8);cn,_=cv2.findContours(pk,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);pk[:]=0;cv2.drawContours(pk,cn,-1,1,-1);pk=pk>0
    for k in range(3): item(f,'pillowcases',opt_(f,'pillowcases',k),h[k],p1,[(1100,690,1730,940)],(1070,660,1760,960),how='grab',prior=pk,band=6,fade=40,z=Z['pillowcases'],rl=dict(lighten=False,near=3,far=10,**N))
    share(f,'pillowcases')
    P1=whole(f,P[f],p1,(0,560,1900,1530));ju=whole(f,PB+'fin-mb1-1.png',p1,(1000,560,1900,1100));M0=M['mb0']['wheels']['cushions']['order']
    for o,C in((M0[0],P1),(M0[3],ju),(M0[1],cell('F',4,p1)[1]),(M0[2],cell('F',5,p1)[1])): item(f,'cushions',o,C,h[0],[(1200,690,1530,905)],(1090,640,1680,960),fade=70,z=Z['cushions'],rl=dict(near=3,far=10,dead=.025,sat=0,top=1.08))
    for k,C in((0,E1),(1,cell('R',2,E1)[1]),(2,cell('R',3,E1)[1])): item(f,'throw',opt_(f,'throw',k),C,p1,[(320,870,1530,1430)],(270,830,1600,1480),how='grab',prior=shape([T1_]),band=12,fade=50,z=Z['throw'],rl=dict(lighten=False,near=5,far=16,dead=.04,sat=0))
    share(f,'throw')
    B2=cv2.dilate(shape([BT]).astype(np.uint8),np.ones((121,121)))>0
    for k,C,i in((0,P1,None),(1,cell('S',2,P1)[1],2),(2,cell('S',3,P1)[1],3)):
        pr=shape([BT])
        if i: pr=key(C,(150,900,1530,1525),lambda L,a,b:(L>38)&(a>-3)&(b>7)&(b<34),close=7,mn=8000)&B2;pr[:,:]&=~(shape([[(440,1240),(700,1185),(900,1195),(900,1530),(440,1530)]]))
        item(f,'bench-throw',opt_(f,'bench-throw',k),C,E1,[(160,920,1500,1520)],(120,860,1540,1530),how='grab',prior=pr,band=10 if k==0 else 5,fade=50,z=Z['bench-throw'],rl=dict(lighten=False,near=5,far=16,dead=.05,sat=0))
    share(f,'bench-throw')
    s_=lambda L:[(int(x*1.0559),int(y*1.0559)) for x,y in L]
    for k,i in((1,2),(2,3)): patch(f,'bedding',opt_(f,'bedding',k),cell('Q',i,p1)[1],(230,800,1830,1530),s_([(850,802),(970,776),(1300,790),(1560,838),(1655,890),(1715,1085),(1705,1120),(1510,1245),(1330,1345),(1320,1470),(1010,1470),(1000,1330),(790,1240),(800,1190),(850,1130),(560,1070),(255,1022),(330,930),(480,860),(700,840)]),z=Z['bedding'])
if __name__=='__main__':
    n=sys.argv[1];OUT.clear();globals()[n]();pickle.dump(OUT,open(f'o-{n}.pkl','wb'));print('DONE')
