from lamp import *
from sheets import go as sheet
OUT.update(pickle.load(open('out1.pkl','rb')));tb,T1=cell('E',3,p1)
def pas(key,base):
    q=OUT[key];x0,y0,_,_=q['box'];o=base.copy();return over(o,x0,y0,q['obj'])
def mk(f,s): return (f,s,opt_(f,s,0))
def pm(img,m,base): a=cv2.GaussianBlur(m.astype(np.float32),(0,0),.8)[...,None];return base*(1-a)+img*a
_,F3=cell('fix',3,P['mb1']);dm=shape([[(1019,826),(1024,821),(1045,819),(1066,821),(1071,826),(1070,839),(1021,839)]])
_,F0=cell('fix',0,P['mb0'])
def rack(key,src,base):
    q=OUT[key];x0,y0,x1,y1=q['box'];m=np.zeros((H,W),np.uint8);m[y0:y1,x0:x1]=(q['obj'][...,3]>60);m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((7,7)));return pm(src,m>0,base)
r='fixed-rack';h='magazine-holder'
cx=lambda f,s:{'mb0':dict(nv=(680,900,260),di=(745,965,190),ra=(2540,1370,370),si=(235,810,320),pl=(2490,1215,420),ca=(2062,955,320),s0=(690,640,380),s1=(2045,645,380)),'mb1':dict(nv=(968,780,230),di=(1040,825,150),ra=(2330,1355,360),si=(503,710,260),pl=(2500,1240,420),ca=(1902,890,270),s0=(1040,655,300),s1=(1935,650,360))}[f][s]
for n,f,ea,pl_ in(('K','mb0',E0,p0),('L','mb1',T1,p1)):
    e1=E1W[f]
    C=[('nv',pas(mk(f,'nightstand-vase'),ea)),('di',pas(mk(f,'trinket-dish'),ea) if f=='mb0' else pm(F3,dm,ea)),('ra',rack((f,r,h),F0 if f=='mb0' else P[f],e1)),('si',pas(mk(f,'sill-vase'),pl_)),('pl',pas(mk(f,'planter'),pl_)),('ca',pas(mk(f,'candle-holders'),pl_)),('s0',pm(e1,S0[f,0],pl_)),('s1',pm(e1,S0[f,1],pl_))]
    sheet(n,4,2,[((f,s,0,''),im,*cx(f,s)) for s,im in C])
