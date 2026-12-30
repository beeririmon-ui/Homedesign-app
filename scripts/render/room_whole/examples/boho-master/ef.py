from sheets import *
a,b='mb0','mb1'
def scl(l,k,ax,ay,dx=0,dy=0): 
    M=np.float32([[k,0,ax*(1-k)+dx],[0,k,ay*(1-k)+dy]]);l=l.copy();l[...,:3]*=l[...,3:]/255;o=cv2.warpAffine(l,M,(W,H),flags=cv2.INTER_AREA);o[...,:3]/=np.maximum(o[...,3:]/255,1e-3);return o
# sconce 3 guide for MB0: our own MB1 picture of the same lamp (sheet C, cell 4), cut out, scaled onto the MB0 lamp
j=json.load(open('in-C.json'));res=cv2.imread('r-sC.png');k,bx=j['cells'][3];C=A.back(res,PL[b].astype(np.uint8),3,bx,4,2).astype(np.float32)
x0,y0,x1,y1=1840,500,2030,740;c=C[y0:y1,x0:x1];p=isnet(c);lay_=np.zeros((H,W,4),np.float32);lay_[y0:y1,x0:x1,:3]=c;lay_[y0:y1,x0:x1,3]=np.clip((p-.3)/.4,0,1)*255
ys,xs=np.where(lay_[...,3]>128);bb=(xs.min(),ys.min(),xs.max(),ys.max());print('mb1 lamp',bb)
def onto(dst,flip):
    L=lay_[...,::1];X0,Y0,X1,Y1=dst;s=(Y1-Y0)/(bb[3]-bb[1]);src=lay_[bb[1]-3:bb[3]+4,bb[0]-3:bb[2]+4]
    if flip: src=src[:,::-1]
    src=cv2.resize(src,None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC);o=np.zeros((H,W,4),np.float32);h,w=src.shape[:2];x=int((X0+X1)/2-w/2);y=int(Y0-3*s);o[y:y+h,x:x+w]=src.clip(0,255);return o
def bbx(f,s,k,lo=0,hi=W):
    al=layer(f,s,k)[...,3];al=al.copy();al[:,:lo]=0;al[:,hi:]=0;ys,xs=np.where(al>60);return xs.min(),ys.min(),xs.max(),ys.max()
gL=collage(PL[a],[onto(bbx(a,'bedside-sconces',2,0,1300),False)]);gR=collage(PL[a],[onto(bbx(a,'bedside-sconces',2,1300,W),True)])
d3=collage(E1W[a],[scl(clean(layer(a,'trinket-dish',2),'trinket-dish'),.95,752,990)])
nv=put(a,'nightstand-vase',1,E1W[a])
tr=put(b,'nightstand-tray',0,PL[b]);cv2.imwrite('mb1-tray0-guide.png',tr);nv1=put(b,'nightstand-vase',1,tr)
if __name__=='__main__':
    go('E',4,2,[((a,'trinket-dish',2,''),d3,750,960,190),((a,'nightstand-vase',1,''),nv,695,900,260),((b,'nightstand-vase',1,''),nv1,975,780,240),((b,'nightstand-tray',0,''),tr,970,820,230),((a,'bedside-sconces',2,'L'),gL,690,650,400),((a,'bedside-sconces',2,'R'),gR,2050,650,400),((a,'curtains',1,''),E1W[a],280,330,600),((a,'curtains',2,''),put(a,'curtains',2,PL[a]),540,620,1080)])
    ju=load('/tmp/claude-0/s/413234451779/scratchpad/pbm/fin-mb1-1.png')
    go('F',4,2,[((b,'curtains',1,''),E1W[b],500,440,780),((b,'curtains',2,''),put(b,'curtains',2,PL[b]),560,440,790),((b,'bench-throw',2,''),P[b],870,800,1360),((a,'pillowcases',2,''),E1W[a],1372,880,940),((b,'cushions',1,''),ju,1400,790,520),((b,'cushions',2,''),P[b],1400,790,520),((b,'candle-holders',2,''),put(b,'candle-holders',2,PL[b]),1900,840,220),((b,'sill-vase',1,''),put(b,'sill-vase',1,PL[b]),515,705,230)])
