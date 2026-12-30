import math
WD,H=2720,1530
class C:
    def __init__(s,x,y,z,yaw,u0,v0,hy=None,k=24/36):
        a=math.radians(yaw); s.c=(x,y,z); s.f=(-math.sin(a),-math.cos(a)); s.r=(math.cos(a),-math.sin(a)); s.u0,s.v0,s.k=u0*WD,(hy if hy is not None else v0*H),k*WD
    def P(s,X,Y,Z):
        dx,dy=X-s.c[0],Y-s.c[1]; d=s.f[0]*dx+s.f[1]*dy; x=s.r[0]*dx+s.r[1]*dy
        return s.u0+s.k*x/d, s.v0+s.k*(s.c[2]-Z)/d, d
D1=lambda hy=None:C(2.8,3.8,1.1,-56,.52,.43,hy)
D2=lambda hy=None:C(2.8,3.8,1.1,-91,.52,.43,hy)
MB0=lambda hy=None:C(-.7,21.05,1.05,0,.5,.46,hy)
MB1=lambda hy=None:C(1.6,21.2,1.05,33.7,.5,.418,hy)
