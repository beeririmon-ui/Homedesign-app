import numpy as np, math
WD,H=2720,1530
class MC:
    def P(s,X,Z): d=5.9; return ((.5+35/36*(X-.1)/d)*WD,(.56-35/20.25*(Z-1.1)/d)*H)
class Y:
    def __init__(s,x,y,z,yaw,lens,u0,v0): s.c=(x,y,z); s.y=math.radians(yaw); s.k=lens/36; s.u0,s.v0=u0,v0
    def P(s,X,Z):
        f=(-math.sin(s.y),-math.cos(s.y)); r=(math.cos(s.y),-math.sin(s.y)); dx,dy=X-s.c[0],-s.c[1]; d=f[0]*dx+f[1]*dy; x=r[0]*dx+r[1]*dy
        return ((s.u0+s.k*x/d)*WD,(s.v0+s.k*16/9*(s.c[2]-Z)/d)*H)
MED=Y(.83,4.69,1.0,23,24,.49,.63); BO=Y(.83,4.64,.9,17,24,.5,.58)
def inv(c,u,v):
    from numpy import array
    lo,hi=-4.,4.
    for _ in range(60):
        m=(lo+hi)/2
        if c.P(m,1.4)[0]<u: lo=m
        else: hi=m
    X=(lo+hi)/2; a=c.P(X,0)[1]; b=c.P(X,2)[1]; return X,(v-a)/(b-a)*2
if __name__=='__main__':
    for n,c,Q in(('MC',MC(),[(803,559),(1460,559),(807,812),(1458,814)]),('MED',MED,[(1415,665),(1589,651),(1415,911),(1591,910),(1615,651),(1804,639),(1617,911),(1809,905),(1832,636),(2035,621),(1831,906),(2039,905)]),('BO',BO,[(1359,573),(1541,564),(1363,831),(1542,832),(1563,564),(1761,554),(1568,830),(1762,831),(1784,551),(1999,541),(1787,829),(1999,827)])):
        print(n,[tuple(round(v,3) for v in inv(c,*q)) for q in Q])
    print('MED sconce',inv(MED,2156,650),inv(MED,1334,680),'BO sconces',inv(BO,1310,570),inv(BO,2070,560),'disc',inv(BO,2249,670),inv(BO,2466,670), 'sofa top',inv(BO,1300,940),inv(BO,2100,940))
