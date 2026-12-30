from g5 import *
box=(740,650,1180,898-0);y1=650+round(440*9/16);i=cropto(S+'f1.png',(740,650,1180,y1),'in-tr.png')
call('c-tr-1',[i,r+'tray-1.img'],"Edit image 1, a bedside corner. There are two trays by mistake, one over the other. Keep only ONE: the flat rectangular acacia wood tray with a low rim and rounded corners of image 2 (the large one at the lower left), 30 cm long, lying flat on the dark bedside table, partly hidden by the bed. On it stand only the tall cream ribbed vase exactly as it is, and at its right one small shallow cream stoneware dish. The table top, the bedding and the wall are clean and whole."+T)
def warm(f,cen,ax):
  a=cv2.imread(S+f);m=np.zeros(a.shape[:2],np.uint8);cv2.ellipse(m,cen,ax,0,0,360,255,-1);m=cv2.GaussianBlur(m,(0,0),3)[...,None]/255.
  l=cv2.cvtColor(a,cv2.COLOR_BGR2LAB).astype(np.float32);hi=np.clip((l[...,2]-150)/25,0,1);l[...,2]-=hi*np.clip(l[...,2]-150,0,99)*.55;l[...,1]-=hi*np.clip(l[...,1]-134,0,99)*.4
  g=cv2.cvtColor(l.clip(0,255).astype(np.uint8),cv2.COLOR_LAB2BGR);cv2.imwrite(S+f,(a*(1-m)+g*m).astype(np.uint8))
back(S+'f1.png',(740,650,1180,y1),S+'mb1-none.png' if 0 else S+'c-tr-1.png','f1t.png',[(840,690),(1090,690),(1110,872),(790,872)],f=14)
warm('f1t.png',(1382,432),(90,104));warm('f0.png',(1365,447),(122,122))
b=cv2.imread(S+'f1t.png');a=cv2.imread(S+'f0.png');c=lambda q,x0,y0,x1,y1:cv2.resize(q[y0:y1,x0:x1],(900,506))
cv2.imwrite(S+'gc.jpg',np.vstack([c(b,740,650,1180,y1),np.hstack([c(a,1040,200,1680,560)[:,::2][:,:450],c(b,1080,240,1720,600)[:,::2][:,:450]])]))
