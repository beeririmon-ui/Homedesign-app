from go import *
exec(open(S+'20.py').read().split('tab=P(')[0].split("g=cv2.resize")[0]) if 0 else None
W_,H_=2576,1438;c=PLAN['MB1-right-table']['crop']
rd=lambda p:cv2.resize(cv2.imread(p),(W_,H_),interpolation=cv2.INTER_AREA).astype(np.float32)
g1,g2=rd(S+'right-table-1.png'),rd(S+'right-table-2.png')
def P(*q):
  m=np.zeros((H_,W_),np.uint8)
  for p in q: cv2.fillPoly(m,[np.int32(p)],255)
  return m
pit=P([(1092,440),(1110,426),(1290,426),(1345,436),(1372,480),(1370,540),(1347,630),(1337,690),(1302,850),(1282,925),(1230,940),(1130,934),(1110,900),(1063,680),(1060,600),(1088,540),(1140,500),(1138,480)]);hole=P([(1280,460),(1325,457),(1349,490),(1341,560),(1330,568),(1305,530),(1267,495)]);pit[hole>0]=0
jar=P([(1428,655),(1440,641),(1585,641),(1598,660),(1594,725),(1642,780),(1656,830),(1642,890),(1602,950),(1540,967),(1470,962),(1420,922),(1378,830),(1383,780),(1436,725),(1438,690)])
tab=P([(905,924),(1040,889),(1110,890),(1290,905),(1420,915),(1600,935),(1880,960),(1960,1010),(1966,1438),(700,1438),(720,1010)])
ob=np.maximum(np.maximum(pit,jar),tab)
sz=P([(1310,440),(1660,440),(1660,620),(1900,630),(1900,970),(1290,925)])
L=cv2.cvtColor(g2.astype(np.uint8),6);low=cv2.resize(L,None,fx=1/8,fy=1/8,interpolation=cv2.INTER_AREA);bm=(cv2.resize(cv2.dilate(np.maximum(sz,ob),np.ones((15,15))),(low.shape[1],low.shape[0]))>0).astype(np.uint8)
b=cv2.resize(cv2.GaussianBlur(cv2.inpaint(low,bm,6,cv2.INPAINT_TELEA).astype(np.float32),(0,0),2),(W_,H_),interpolation=cv2.INTER_CUBIC)
r=np.clip(cv2.GaussianBlur(L.astype(np.float32),(0,0),3)/b,.5,1);r=np.clip(r+.03,0,1)
# under the objects: nearest shadow value, so no light rim shows at their edge
rr=cv2.inpaint((r*255).astype(np.uint8),cv2.dilate(ob,np.ones((11,11))),5,cv2.INPAINT_TELEA).astype(np.float32)/255
m=cv2.GaussianBlur(sz,(0,0),14).astype(np.float32)/255;rr=1-(1-rr)*np.clip(m*1.6,0,1)
# clean wall of the room at 1x
e=cv2.imread(C71+'empty/MB1.png');wl=cv2.resize(e[c[1]:c[3],c[0]:c[2]],(W_,H_),interpolation=cv2.INTER_CUBIC).astype(np.float32)
base=cv2.resize(crop(S+'s8.png',c),(W_,H_),interpolation=cv2.INTER_CUBIC).astype(np.float32)
oz=cv2.dilate(np.maximum(pit,jar),np.ones((55,55)));z=cv2.GaussianBlur(np.maximum(oz,sz),(0,0),12).astype(np.float32)[...,None]/255
o=base*(1-z)+wl*z;o*=rr[...,None]
gi=np.clip(base[1060:1300,800:1600].reshape(-1,3).mean(0)/g1[1060:1300,800:1600].reshape(-1,3).mean(0),.85,1.18);print(gi)
a=cv2.GaussianBlur(cv2.erode(ob,np.ones((5,5))),(0,0),1.5).astype(np.float32)[...,None]/255;tl=P([(700,870),(2000,870),(2000,1330),(700,1330)]);tf=cv2.GaussianBlur(tl,(0,0),12).astype(np.float32)[...,None]/255
a=a*np.maximum(tf,(np.maximum(pit,jar)>0)[...,None]);o=o*(1-a)+g1*gi*a
s=cv2.imread(S+'s8.png');s[c[1]:c[3],c[0]:c[2]]=cv2.resize(o,(c[2]-c[0],c[3]-c[1]),interpolation=cv2.INTER_AREA).clip(0,255);cv2.imwrite(S+'s9.png',s)
cv2.imwrite(S+'v.png',cv2.resize(crop(S+'s9.png',[1640,640,2240,1040]),None,fx=2.4,fy=2.4,interpolation=3))
