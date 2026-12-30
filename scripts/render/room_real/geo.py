import numpy as np,cv2,math
W,H=2720,1530;F=24/36*W
C={'mb0':((-.7,21.05,1.05),0,.5,.46),'mb1':((1.6,21.2,1.05),33.7,.5,.418)}
def P(c,p):
  (x,y,z),t,u0,v0=C[c];t=math.radians(t);d=np.array(p,float)-[x,y,z];f=d@[-math.sin(t),-math.cos(t),0];r=d@[math.cos(t),-math.sin(t),0]
  return (u0*W+F*r/f, v0*H-F*d[2]/f)
Y=17.66
