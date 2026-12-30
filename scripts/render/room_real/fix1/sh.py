from lib import *
"""python sh.py out.jpg height v|h files.. (optional file:x0,y0,x1,y1)"""
o,h,d=sys.argv[1],int(sys.argv[2]),sys.argv[3];L=[]
for n in sys.argv[4:]:
  f,_,c=n.partition(':');i=cv2.imread(f if f[0]=='/' else S+f)
  if c: x0,y0,x1,y1=map(int,c.split(','));i=i[y0:y1,x0:x1]
  k=h/i.shape[0];L.append(cv2.resize(i,(round(i.shape[1]*k),h),interpolation=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC))
if d=='v': w=max(i.shape[1] for i in L);L=[cv2.copyMakeBorder(i,0,6,0,w-i.shape[1],cv2.BORDER_CONSTANT) for i in L]
else: L=[cv2.copyMakeBorder(i,0,0,0,6,cv2.BORDER_CONSTANT) for i in L]
cv2.imwrite(S+o,(np.vstack if d=='v' else np.hstack)(L))
