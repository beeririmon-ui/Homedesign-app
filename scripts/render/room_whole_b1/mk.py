"""mk.py: helpers of the round. Working canvas = 2752x1536 (the model's own 2K size; a 2720x1530 frame loses 6 rows top and bottom to fit it).
towork(img)  frame -> working canvas;  tofinal(img, plate)  working canvas -> 2720x1530, the 6 lost rows come from mirrored rows.
prep(base, out, box, greys, boxes): crop upscaled for the model with grey patches over what must be redrawn, and a second copy with magenta size boxes."""
import cv2,numpy as np
def towork(i): i=cv2.resize(i,(2720,1530),interpolation=3);return cv2.resize(i[6:1524],(2752,1536),interpolation=3)
def tofinal(i): i=cv2.resize(i,(2720,1518),interpolation=cv2.INTER_AREA);return cv2.copyMakeBorder(i,6,6,0,0,cv2.BORDER_REFLECT_101)
def pts(s): return np.int32([tuple(map(int,p.split(','))) for p in s.split()])
def prep(base,out,box,greys=(),boxes=(),W=2048):
    x0,y0,x1,y1=box;im=base.copy()
    for g in greys:
        if len(g.split())==2: (a,b),(c,d)=pts(g);cv2.rectangle(im,(int(a),int(b)),(int(c),int(d)),(128,128,128),-1)
        else: cv2.fillPoly(im,[pts(g)],(128,128,128))
    s=max(1,W/(x1-x0));c=cv2.resize(im[y0:y1,x0:x1],None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4);cv2.imwrite(out+'.png',c)
    if boxes:
        for n,b in boxes:
            (a,e),(f,d)=pts(b);p=[int((v-o)*s) for v,o in zip((a,e,f,d),(x0,y0,x0,y0))];cv2.rectangle(c,p[:2],p[2:],(255,0,255),max(3,int(3*s)));cv2.putText(c,str(n),(p[0],p[1]-8),0,1.1,(255,0,255),3)
        cv2.imwrite(out+'-box.png',c)
