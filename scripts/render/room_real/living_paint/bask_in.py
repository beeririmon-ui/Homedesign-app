from p import *
i=cv2.imread(S+'cur11.png');e=cv2.imread('../empty/M0-B.png').astype(np.float32)
V=lambda p:np.int32([(680+x/2,1020+y/2) for x,y in p])
PL=V([(185,182),(240,178),(300,186),(370,180),(425,178),(440,200),(455,295),(462,325),(450,352),(425,440),(400,468),(290,474),(215,468),(178,440),(150,350),(130,318),(135,295),(160,280)])
FR=V([(468,198),(744,198),(752,240),(770,330),(783,350),(770,375),(765,450),(735,495),(600,512),(510,500),(460,460),(440,385),(426,352),(455,330),(468,270)])
HP=[V([(183,180),(180,155),(122,88),(116,92),(150,140),(186,178)]),V([(425,178),(435,145),(484,98)])]
HF=[V([(540,210),(540,130),(570,105),(610,102),(650,120),(672,165),(674,212)]),V([(548,200),(552,160),(590,132),(640,122)])]
M=lambda P:cv2.fillPoly(np.zeros(i.shape[:2],np.uint8),[P],255)
mp,mf=M(PL),M(FR)
hp,hf=np.zeros_like(mp),np.zeros_like(mp)
for l in HP: cv2.polylines(hp,[l],False,255,9)
for l in HF: cv2.polylines(hf,[l],False,255,9)
bg=cv2.inpaint(i,cv2.bitwise_or(hp,hf)&~mp&~mf,4,cv2.INPAINT_TELEA).astype(np.float32)
u=cv2.dilate(mp|mf,np.ones((9,9)));ring=(cv2.dilate(u,np.ones((25,25)))>0)&(u==0)
ga=bg[ring].mean(0)/e[ring].mean(0);a=cv2.GaussianBlur(u,(0,0),3)[...,None]/255.
bg=bg*(1-a)+(e*ga).clip(0,255)*a
def put(bg,m,A):
  M_=np.float32(A);s=cv2.warpAffine(i,M_,(2720,1530),flags=cv2.INTER_AREA).astype(np.float32);k=cv2.warpAffine(cv2.GaussianBlur(m,(0,0),.7),M_,(2720,1530))[...,None]/255.
  return bg*(1-k)+s*k
def sh(bg,c,ax): 
  m=np.zeros(bg.shape[:2],np.float32);cv2.ellipse(m,c,ax,0,0,360,1,-1);m=cv2.GaussianBlur(m,(0,0),7)[...,None];return bg*(1-.4*m)
# planter squeezed to 140 px, front basket 160 px (input only)
sx=140/166.;cx=828;bg=sh(bg,(cx+35,1246),(75,8));o=put(bg,mp|hp,[[sx,0,cx-sx*828],[0,1,0]])
s=160/178.;o=sh(o,(995,1268),(80,8));o=put(o,mf|hf,[[s,0,972-s*982],[0,s,1274-s*1275]])
o=o.copy();rx,ry=972-s*(982-983),1274-s*(1275-1120)
cv2.ellipse(o,(int(rx),int(ry)+1),(61,8),0,0,360,(96,150,190),-1,cv2.LINE_AA);cv2.ellipse(o,(int(rx),int(ry)+1),(56,6),0,0,360,(45,75,105),-1,cv2.LINE_AA)
o=o.clip(0,255).astype(np.uint8)
# front handles again over the mouth
k=cv2.warpAffine(hf,np.float32([[s,0,972-s*982],[0,s,1274-s*1275]]),(2720,1530))[...,None]/255.;w=cv2.warpAffine(i,np.float32([[s,0,972-s*982],[0,s,1274-s*1275]]),(2720,1530))
o=(o*(1-k)+w*k).astype(np.uint8)
cv2.imwrite(S+'tb.png',o);see('tb.png',(620,980,1130,1300),w=1530)
