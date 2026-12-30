from r6 import *
from stack import load_all
def alph(O,f,s,k):
    q=O[f,s,opt_(f,s,k)];m=np.zeros((H,W),np.float32);x0,y0,x1,y1=q['box'];m[y0:y1,x0:x1]=q['obj'][...,3]/255.;return m
def y_a():
    PB=S+'pbm/';O=load_all();f='mb0';ex=big([PA,PB_,T0],41)
    for k,pl in((1,[(1200,832),(1385,784),(1448,752),(1570,930),(1295,1000)]),(2,None)):
        C=whole(f,PB+f'fin-mb0-{k}.png',E0,(1000,680,1720,1060));item(f,'cushions',opt_(f,'cushions',k),C,E0,[(1180,745,1575,1002)],(1080,690,1690,1050),fade=70,z=Z['cushions'],poly=pl or [(1180,790),(1498,745),(1560,935),(1225,985)],one=True,rl=dict(near=3,far=10,dead=.025,top=1.05,**WT))
    item(f,'throw',opt_(f,'throw',2),cell('W0',0,E0,ex)[1],p0,[(380,1000,2350,1490)],(330,960,2400,1530),am=alph(O,f,'throw',1),z=Z['throw']);
    for q in('dark','light'): OUT[f,'throw',opt_(f,'throw',2)][q]=O[f,'throw',opt_(f,'throw',0)][q]
    f='mb1';item(f,'throw',opt_(f,'throw',2),cell('W1',0,E1,big([T1_,D1],41))[1],p1,[(320,870,1530,1430)],(270,830,1600,1480),am=alph(O,f,'throw',1),z=Z['throw'])
    for q in('dark','light'): OUT[f,'throw',opt_(f,'throw',2)][q]=O[f,'throw',opt_(f,'throw',0)][q]
    _,T1=cell('E',3,p1);go(f,'fixed-dish','trinket-dish',('T',0,T1),T1,[(1005,808,1088,842)],m=30,poly=[(1024,812),(1076,812),(1076,834),(1024,834)])
def y_b():
    O=load_all();f='mb1';P1=whole(f,P[f],p1,(0,560,1900,1530));tE=teal(E1,f,[],D1);exd=big([D1,BT],41)
    for k,i in((1,2),(2,3)): item(f,'bench-throw',opt_(f,'bench-throw',k),cell('S',i,P1,exd)[1],E1,[(160,920,1560,1520)],(120,860,1600,1530),am=alph(O,f,'bench-throw',k),key=True,one=True,fade=50,z=Z['bench-throw'],rb=tE,rl=dict(lighten=False,near=5,far=16,dead=.05,reach=70,**WT))
if __name__=='__main__':
    n=sys.argv[1];globals()[n]();pickle.dump({k:v for k,v in OUT.items()},open(f'o-{n}.pkl','wb'));print('DONE')
