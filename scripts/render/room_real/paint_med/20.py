from go import *
g=cv2.resize(cv2.imread(S+'right-table-1.png'),(2576,1438),interpolation=cv2.INTER_AREA).astype(np.float32);H_,W_=g.shape[:2]
def P(*q):
  m=np.zeros((H_,W_),np.uint8)
  for p in q: cv2.fillPoly(m,[np.int32(p)],255)
  return m
pit=P([(1092,440),(1110,430),(1290,428),(1345,440),(1370,480),(1368,540),(1345,630),(1335,690),(1300,850),(1280,925),(1230,940),(1130,932),(1110,900),(1065,680),(1062,600),(1090,540),(1140,500),(1138,480)]);hole=P([(1278,458),(1325,455),(1350,490),(1342,560),(1330,570),(1305,530),(1265,495)]);pit[hole>0]=0
jar=P([(1428,655),(1440,643),(1585,643),(1596,660),(1592,725),(1640,780),(1654,830),(1640,890),(1600,950),(1540,965),(1470,960),(1420,920),(1380,830),(1385,780),(1438,725),(1440,690)])
tab=P([(900,925),(1040,890),(1110,890),(1290,905),(1420,915),(1600,935),(1880,962),(1960,1010),(1966,1438),(700,1438),(720,1010)])
obj=np.maximum(np.maximum(pit,jar),tab);obj=cv2.dilate(obj,np.ones((9,9)))
wall=P([(1060,240),(2230,240),(2230,1438),(1950,1438),(1950,960),(1060,890)])
# plain plaster: heavy low tone of the wall + the grain of its own clean part
low=cv2.resize(g,None,fx=1/16,fy=1/16,interpolation=cv2.INTER_AREA).clip(0,255).astype(np.uint8);bad=P([(1040,250),(2030,240),(2150,1438),(1950,1438),(1040,960)]);bm=(cv2.resize(np.maximum(bad,obj),(low.shape[1],low.shape[0]),interpolation=cv2.INTER_AREA)>0).astype(np.uint8)
lo=cv2.resize(cv2.GaussianBlur(cv2.inpaint(low,bm,8,cv2.INPAINT_NS).astype(np.float32),(0,0),3),(W_,H_),interpolation=cv2.INTER_CUBIC)
ps=g[20:230,1300:2200];hp=ps-cv2.GaussianBlur(ps,(0,0),25);til=np.vstack([hp,hp[::-1]]*4);til=np.hstack([til,til[:,::-1]]*2)[:H_,:W_];pl=lo+til
def sh(m,dx,dy,b): return cv2.GaussianBlur(cv2.warpAffine(m,np.float32([[1,0,dx],[0,1,dy]]),(W_,H_)),(0,0),b)[...,None]/255.
pl*=1-.24*np.maximum(sh(pit,230,35,26),sh(jar,200,20,26))
k=np.clip(cv2.GaussianBlur(wall,(0,0),12).astype(np.float32)/255,0,1)*(1-cv2.GaussianBlur(obj,(0,0),2).astype(np.float32)/255);k=k[...,None];o=g*(1-k)+pl*k
cv2.imwrite(S+'right2-in.png',o.clip(0,255).astype(np.uint8));cv2.imwrite(S+'v.png',o.clip(0,255).astype(np.uint8)[150:1150,800:2400])
