from post import *
S=W+'st/'; o=np.load(S+'out/ring-board.npy').astype(np.float32); yy,xx=np.mgrid[0:1024,0:1024]; lum=o.mean(2)
z=np.hypot(xx-409,yy-230)<54; g=z&(lum>.75); g=cv2.morphologyEx(g.astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); n,l,s,_=cv2.connectedComponentsWithStats(g); g=l==1+np.argmax(s[1:,4])
g=cv2.dilate(g.astype(np.uint8),np.ones((3,3),np.uint8))>0; o[g]=np.minimum(o[g],1.)
m=cv2.imread(S+'out/ring-board-mask.png',0)>127; m&=~g; flat.save(o,S+'out/ring-board.png'); np.save(S+'out/ring-board.npy',o.astype(np.float16)); cv2.imwrite(S+'out/ring-board-mask.png',m.astype(np.uint8)*255)
im=cv2.imread(S+'out/ring-board.png'); a=cv2.resize(im[130:430,330:630],(900,900),interpolation=cv2.INTER_CUBIC); b=cv2.resize(im[500:800,500:800],(900,900),interpolation=cv2.INTER_CUBIC); cv2.imwrite(W+'v/ring.jpg',np.hstack([a,b]))
