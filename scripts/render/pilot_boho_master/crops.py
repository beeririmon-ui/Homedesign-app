"""crops.py <img> <out.jpg> x0,y0,x1,y1 ... : x2 crops side by side for the eye gate (canvas 2720x1530)."""
import sys,cv2,numpy as np
im=cv2.resize(cv2.imread(sys.argv[1]),(2720,1530),interpolation=3);o=[]
for b in sys.argv[3:]:
    x0,y0,x1,y1=map(int,b.split(','));o.append(cv2.resize(im[y0:y1,x0:x1],None,fx=2,fy=2,interpolation=3))
h=max(c.shape[0] for c in o);cv2.imwrite(sys.argv[2],np.hstack([cv2.copyMakeBorder(c,0,h-c.shape[0],0,12,cv2.BORDER_CONSTANT) for c in o]))
