"""hole.py <base> <out> x0,y0,x1,y1 "poly" [bx0,by0,bx1,by1]: a crop whose old product is taken out (flat grey patch), so the model must draw the place again; optional magenta size box drawn on a second copy."""
import sys,cv2,numpy as np
im=cv2.imread(sys.argv[1]);x0,y0,x1,y1=map(int,sys.argv[3].split(','));P=np.int32([tuple(map(int,p.split(','))) for p in sys.argv[4].split()])
cv2.fillPoly(im,[P],(128,128,128));s=2048/(x1-x0);c=cv2.resize(im[y0:y1,x0:x1],None,fx=s,fy=s,interpolation=2);cv2.imwrite(sys.argv[2],c)
if len(sys.argv)>5:
    b=[int((v-o)*s) for v,o in zip(map(int,sys.argv[5].split(',')),(x0,y0,x0,y0))];cv2.rectangle(c,b[:2],b[2:],(255,0,255),8);cv2.imwrite(sys.argv[2].replace('.png','-box.png'),c)
