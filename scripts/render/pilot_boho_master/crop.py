"""crop.py <base> <out> x0,y0,x1,y1 [bx0,by0,bx1,by1]: the crop sent to the model, upscaled to 2048 wide; with a box also writes <out>-box (magenta size guide)."""
import sys,cv2
im=cv2.imread(sys.argv[1]);assert im.shape[:2]==(1530,2720)
x0,y0,x1,y1=map(int,sys.argv[3].split(','));c=im[y0:y1,x0:x1];s=2048/(x1-x0) if x1-x0<1500 else 1;c=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4);cv2.imwrite(sys.argv[2],c)
if len(sys.argv)>4:
    b=[int((v-o)*s) for v,o in zip(map(int,sys.argv[4].split(',')),(x0,y0,x0,y0))];cv2.rectangle(c,b[:2],b[2:],(255,0,255),8);cv2.imwrite(sys.argv[2].replace('.png','-box.png'),c)
