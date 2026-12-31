from b3 import *
def grid(n,x0,y0,x1,y1,z,st=20):
  i=cv2.resize(V3['mb0'][y0:y1,x0:x1].clip(0,255).astype(np.uint8),None,fx=z,fy=z,interpolation=2);i=np.uint8(255*(i/255.)**.6)
  for x in range((x0//st+1)*st,x1,st): cv2.line(i,(int((x-x0+.5)*z),0),(int((x-x0+.5)*z),i.shape[0]),(255,255,0),1);cv2.putText(i,str(x),(int((x-x0)*z)+3,12),0,.4,(255,255,255),1)
  for y in range((y0//st+1)*st,y1,st): cv2.line(i,(0,int((y-y0+.5)*z)),(i.shape[1],int((y-y0+.5)*z)),(255,255,0),1);cv2.putText(i,str(y),(2,int((y-y0)*z)+14),0,.4,(255,255,255),1)
  wr(n,i)
grid('g1.png',2235,1240,2375,1390,9);grid('g2.png',2320,1360,2460,1530,7)
