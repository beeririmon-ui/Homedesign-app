import cv2,numpy as np
O='/home/user/homedesign-app/assets/renders/room-whole-b1-2026-12-30/'
N={'living':'boho-living-room','mb0':'mediterranean-master','mb1':'mediterranean-master-mb1','b2':'mediterranean-bath','b1':'mediterranean-bath-b1'}
Z={'living':[('left lamp',1180,520,340,200),('right lamp, wall plate',2020,460,480,340),('candle holders, tray, bowl',1420,1050,480,240),('runner',1070,1150,400,350),('beam ends, top',400,0,900,60),('beam end, cord, top',1400,0,1240,60),('rug, bottom edge',380,1460,900,70)],
'mb0':[('left lamp',660,430,340,260),('right lamp',1880,430,340,260),('tray, slab',520,820,340,220),('candle plates',1890,820,340,220),('ceiling, top',330,0,1100,70),('ceiling, top right',1500,0,1220,70)],
'mb1':[('left lamp',960,340,340,240),('right lamp',1780,300,340,240),('vase, tray, slab',860,700,260,180),('pitcher, jar, plates',1690,740,360,240),('throw, bedding',560,900,1100,600),('ceiling, top',440,0,1160,70),('floor, bottom',100,1450,1300,80),('floor, bottom right',1300,1450,1300,80)],
'b2':[('soap bottles',410,690,280,180),('soap dispenser',1960,740,320,210),('hand towel',2290,760,300,600),('rod, top',300,0,900,80),('curb, mat, bottom',680,1440,680,90)],
'b1':[('slab lamp',1960,310,320,260),('bottles',2040,740,300,180),('cup',780,690,220,130),('basket',2060,1210,280,270),('vault, top',180,0,1100,80),('floor, bottom',260,1450,1100,80),('floor, bottom right',1300,1450,1100,80)]}
def t(i,s,h=36):
    c=np.full((i.shape[0]+h,i.shape[1],3),18,np.uint8);c[h:]=i;cv2.putText(c,s,(8,26),0,.7,(240,240,240),2,cv2.LINE_AA);return c
import os
for k,n in N.items():
    p=O+n+'--v2.png';assert not os.path.exists(p),p
    a=cv2.imread(f'f-{k}.png');b=cv2.imread(O+n+'.png');assert a.shape==(1530,2720,3);cv2.imwrite(p,a,[cv2.IMWRITE_PNG_COMPRESSION,9]);rows=[]
    for s,x,y,w,h in Z[k]:
        z=lambda i:cv2.resize(i[y:y+h,x:x+w],None,fx=2,fy=2,interpolation=3);u,v=t(z(b),'v1: '+s),t(z(a),'v2: '+s);rows.append(np.vstack([u,v]) if w>700 else np.hstack([u,v]))
    W=max(r.shape[1] for r in rows);cv2.imwrite(O+f'x2-{n}--v2.jpg',np.vstack([cv2.copyMakeBorder(r,0,8,0,W-r.shape[1],0) for r in rows]),[1,84])
    d=np.abs(a.astype(int)-b).max(2)>2;print(n,'changed share %.3f'%d.mean())
