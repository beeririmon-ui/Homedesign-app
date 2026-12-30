from r5 import *
from qrs import teal,D0,D1
WT=dict(sat=0,tint=.12)
s_=lambda L:[(int(x*1.0559),int(y*1.0559)) for x,y in L]
big=lambda polys,n:cv2.dilate(shape(polys).astype(np.uint8),np.ones((n,n)))>0
def x_small():
    f='mb0'
    for k,src,ln in((0,('K2',6),()),(1,('A',0),[(652,532,680,612)]),(2,('H',3),[(672,585,694,622)])):
        s2=('K2',7) if k==0 else ('A',1) if k==1 else ('H',4);l2=() if k==0 else [(2052,532,2080,612)] if k==1 else [(2040,585,2064,622)]
        if k==0: pr=S0[f,0]|S0[f,1]
        elif k==1: pr=al(f,'bedside-sconces',1)
        else:
            pr=np.zeros((H,W),bool)
            for d,fl in((ef.bbx(f,'bedside-sconces',2,0,1300),False),(ef.bbx(f,'bedside-sconces',2,1300,W),True)): pr|=ef.onto(d,fl)[...,3]>90
        for i,(sr,sd,ln_) in enumerate(((src,(585,475,785,760),ln),(s2,(1950,475,2135,760),l2))):
            lim,C=cell(sr[0],sr[1],p0);b=bx([sd],lim,95);b=(b[0],b[1],min(b[2],2165),b[3]);item(f,'bedside-sconces','#%d'%i,C,p0,[sd],b,z=Z['bedside-sconces'],how='grab',prior=pr,band=(3,5,7)[k],line=ln_)
        merge(f,'bedside-sconces',opt_(f,'bedside-sconces',k),['#0','#1'])
    go(f,'sill-vase',1,('T',7),p0,[(165,712,305,935)],m=60);go(f,'candle-holders',0,('T',6),p0,[(1945,925,2062,1008),(2055,925,2180,1008)],m=70)
    go(f,'nightstand-vase',1,('T',2),E0,[(613,800,745,1005)],m=80)
    f='mb1';_,T1=cell('E',3,p1)
    two(f,'bedside-sconces',1,[('C',0),('C',1)],p1,[(970,565,1105,730),(1842,540,2020,758)],how='grab',prior=al(f,'bedside-sconces',1),band=5,line=[(1012,600,1030,642),(1902,588,1924,634)])
    go(f,'framed-art',0,('T',4),p1,[(1295,325,1520,545)]);go(f,'framed-art',1,('T',5),p1,[(1295,325,1520,545)]);go(f,'planter',1,('T',1),p1,[(2375,1040,2640,1435)])
    go(f,'nightstand-vase',1,('T',3,T1),T1,[(922,708,1015,852)],m=60);go(f,'fixed-dish','trinket-dish',('T',0,T1),T1,[(1005,808,1088,842)],m=30)
def x_bed0():
    PB=S+'pbm/';f='mb0';ex=big([PA,PB_,T0],41)
    pk=shape([PA,PB_]);h=[E0,cell('S',6,E0,ex)[1],cell('F',3,E0,ex)[1]]
    for k,C in enumerate(h): item(f,'pillowcases',opt_(f,'pillowcases',k),C,p0,[(925,735,1815,940)],(860,680,1860,985),how='grab',prior=pk,band=8,smooth=9,fade=45,z=Z['pillowcases'],rl=dict(lighten=False,near=3,far=10,**WT))
    share(f,'pillowcases')
    CP=[None,[(1195,835),(1455,750),(1570,930),(1295,1000)],[(1180,790),(1498,745),(1560,935),(1225,985)],[(1195,808),(1450,750),(1558,935),(1290,992)]]
    for k in range(4):
        C=whole(f,PB+f'fin-mb0-{k}.png',E0,(1000,680,1720,1060));item(f,'cushions',opt_(f,'cushions',k),C,E0,[(1180,745,1575,1002)],(1080,690,1690,1050),fade=70,z=Z['cushions'],poly=CP[k],rl=dict(near=3,far=10,dead=.025,top=1.05,**WT))
    for k,C,sh in((0,cell('R',0,E0,ex)[1],0),(1,cell('W0',1,E0,ex)[1],1),(2,cell('R',1,E0,big([D0],41))[1],2)): item(f,'throw',opt_(f,'throw',k),C,p0,[(380,1000,2350,1490)],(330,960,2400,1530),how='grab',prior=shape([T0]),band=13,shrink=sh,fade=50,z=Z['throw'],rl=dict(lighten=False,near=5,far=16,dead=.04,**WT))
    share(f,'throw')
def x_bed1():
    PB=S+'pbm/';f='mb1';red=lambda L,a,b:(a>22)&(L<80);ex=big([T1_,BT],61)
    P1=whole(f,P[f],p1,(0,560,1900,1530));h0=cell('H',0,p1)[1];pw=[(1090,700),(1730,700),(1700,930),(1090,860)]
    ju=whole(f,PB+'fin-mb1-1.png',p1,(1000,560,1900,1100));M0=M['mb0']['wheels']['cushions']['order'];cx=big([[(1215,735),(1490,725),(1490,890),(1215,890)]],21)
    for o,C in((M0[0],P1),(M0[3],ju),(M0[1],cell('F',4,ju)[1]),(M0[2],cell('F',5,P1)[1])): item(f,'cushions',o,C,h0,[(1200,690,1530,905)],(1090,640,1680,960),fade=70,z=Z['cushions'],rl=dict(near=3,far=10,dead=.025,top=1.05,**WT))
    exd=big([D1],41)
    for k,C,sh in((0,E1,1),(1,cell('R',2,E1,exd)[1],2),(2,cell('R',3,E1,exd)[1],2)): item(f,'throw',opt_(f,'throw',k),C,p1,[(320,870,1530,1430)],(270,830,1600,1480),how='grab',prior=shape([T1_]),band=9,shrink=sh,fade=50,z=Z['throw'],rl=dict(lighten=False,near=5,far=16,dead=.04,**WT))
    share(f,'throw')
    B1=[(195,1250),(215,1200),(250,1152),(330,1140),(480,1105),(560,1062),(620,1010),(660,980),(750,955),(850,940),(1000,937),(1150,940),(1250,955),(1340,975),(1400,1000),(1440,1040),(1470,1110),(1522,1215),(1500,1235),(1430,1268),(1365,1295),(1360,1318),(1310,1350),(1270,1395),(1245,1425),(1220,1415),(1190,1340),(1150,1270),(1100,1205),(1050,1155),(960,1125),(870,1085),(850,1100),(820,1155),(790,1178),(680,1200),(560,1230),(478,1255),(465,1300),(455,1380),(448,1500),(420,1502),(392,1480),(385,1425),(300,1385),(280,1345),(272,1300),(240,1270)]
    B2=[(203,1255),(215,1200),(250,1155),(330,1130),(480,1105),(560,1055),(620,1010),(680,975),(800,955),(900,940),(1050,937),(1200,942),(1300,965),(1400,1000),(1440,1040),(1480,1120),(1540,1215),(1530,1240),(1440,1260),(1370,1300),(1365,1320),(1290,1385),(1235,1420),(1220,1415),(1190,1335),(1150,1255),(1110,1200),(1050,1155),(960,1125),(870,1098),(840,1145),(800,1175),(700,1200),(560,1232),(478,1250),(466,1300),(468,1475),(440,1470),(350,1440),(342,1375),(240,1345),(234,1330),(245,1300),(215,1275)]
    tE=teal(E1,f,[],D1)
    for k,C,pl in((0,P1,BT),(1,cell('S',2,P1,big([D1,B1],41))[1],B1),(2,cell('S',3,P1,big([D1,B2],41))[1],B2)): item(f,'bench-throw',opt_(f,'bench-throw',k),C,E1,[(160,920,1560,1520)],(120,860,1600,1530),how='grab',prior=shape([pl]),band=10 if k==0 else 7,shrink=0 if k==0 else 2,smooth=0 if k==0 else 7,fade=50,z=Z['bench-throw'],rb=None if k==0 else tE,rl=dict(lighten=False,near=5,far=16,dead=.05,**WT))
if __name__=='__main__':
    n=sys.argv[1];OUT.clear();globals()[n]();pickle.dump(OUT,open(f'o-{n}.pkl','wb'));print('DONE')
