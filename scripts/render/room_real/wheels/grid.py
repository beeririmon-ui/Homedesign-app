import cv2,numpy as np
def grid(im,b,z,st):
  x,y,X,Y=b;c=cv2.resize(im[y:Y,x:X].clip(0,255).astype(np.uint8),None,fx=z,fy=z,interpolation=cv2.INTER_CUBIC)
  for k in range((x//st+1)*st,X,st): cv2.line(c,(int((k-x)*z),0),(int((k-x)*z),c.shape[0]),(255,255,0),1);cv2.putText(c,str(k),(int((k-x)*z)+2,10),0,.4,(0,255,255),1)
  for k in range((y//st+1)*st,Y,st): cv2.line(c,(0,int((k-y)*z)),(c.shape[1],int((k-y)*z)),(255,255,0),1);cv2.putText(c,str(k),(2,int((k-y)*z)-2),0,.4,(0,255,255),1)
  return c
