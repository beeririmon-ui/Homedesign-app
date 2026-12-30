from m1g import *
def sideblend():
  # k1 without the rough foot guide
  A=crops(guide=False).clip(0,255).astype(np.uint8);cv2.imwrite(S+'k2.png',A)
  back('k2.png',(1010,870,1770,1440),'mb1-side-1.png','k3.png',[(1032,900),(1140,900),(1300,872+16),(1480,905),(1600,945),(1690,1030),(1722,1096),(1606,1150),(1604,1250),(1560,1285),(1400,1400),(1300,1424),(1130,1424),(1032,1300)],f=12)
def footguide():
  A=rd('k3.png').astype(np.float32);fx=[291,484,636,773,890,1007,1090];fy=[1080,1092,1118,1138,1170,1203,1235];bx=[250,477,690,718,887,889,1090];by=[1089,1130,1180,1180,1221,1330,1350]
  o=A.copy();st=poly([(x,np.interp(x,fx,fy)-3) for x in range(348,1006,8)]+[(x,np.interp(x,bx,by)) for x in range(1004,344,-8)])
  k=cv2.GaussianBlur(st,(0,0),1).astype(np.float32)[...,None]/255;c=np.float32([98,122,148]);L=np.zeros((H,W),np.uint8)
  for i,x in enumerate(np.linspace(355,985,20)):
    y=np.interp(x,fx,fy)-6;cv2.line(L,(int(x),int(y)),(int(x-10+ (x-600)*.012),int(y)+200),255,9)
  L=cv2.GaussianBlur(cv2.bitwise_and(L,st),(0,0),1.2).astype(np.float32)[...,None]/255;n=np.random.default_rng(1).normal(0,10,(H,W,1)).astype(np.float32)
  A=A*(1-k)+c*k;A=A*(1-L)+(np.float32([128,152,180])+n)*L;cv2.imwrite(S+'k4.png',A.clip(0,255).astype(np.uint8));crop('k4.png',(330,960,1190,1444),'in-m1f2.png')
if __name__=='__main__': sideblend();footguide()
