from go import *
def tone(base,box,gen,out,sig):
  "low-frequency tone of the generated crop follows the room, where the room is not changing (large sigma)"
  x0,y0,x1,y1=box;b=crop(base,box).astype(np.float32);g=cv2.resize(cv2.imread(gen),(x1-x0,y1-y0),interpolation=cv2.INTER_AREA).astype(np.float32)
  r=(cv2.GaussianBlur(b,(0,0),sig)+4)/(cv2.GaussianBlur(g,(0,0),sig)+4);cv2.imwrite(out,(g*np.clip(r,.75,1.3)).clip(0,255).astype(np.uint8))
b1=[1600,870,2720,1500];b2=[2000,970,2720,1375]
tone(S+'s9.png',b1,S+'magazines-1.png',S+'mag1t.png',60)
back(S+'s9.png',b1,S+'mag1t.png',S+'s10a.png',[[(2108,925),(2330,925),(2400,1000),(2440,1160),(2425,1180),(2440,1230),(2465,1375),(2380,1400),(2180,1400),(2120,1290),(2105,1265)]],f=20,gainon=False)
tone(S+'s9.png',b2,S+'magazines-2.png',S+'mag2t.png',60)
back(S+'s10a.png',b2,S+'mag2t.png',S+'s10.png',[[(2150,1000),(2370,1000),(2400,1100),(2415,1170),(2425,1200),(2440,1300),(2440,1355),(2150,1355),(2130,1300),(2140,1260)]],f=14,gainon=False)
cv2.imwrite(S+'v.png',cv2.resize(crop(S+'s10.png',[1940,880,2720,1420]),None,fx=2,fy=2,interpolation=3))
cv2.imwrite(S+'v2.jpg',cv2.imread(S+'s10.png'),[1,93])
