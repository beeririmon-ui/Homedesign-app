from go import *
g=cv2.imread(S+'left-table-3.png');k=2752/2576
def cl(x0,y0,x1,y1,dx):
  x0,y0,x1,y1,dx=[round(v*k) for v in (x0,y0,x1,y1,dx)];m=np.zeros(g.shape[:2],np.float32);m[y0:y1,x0:x1]=1;m=cv2.GaussianBlur(m,(0,0),2)[...,None];g[:]=(g*(1-m)+np.roll(g,dx,1)*m).astype(np.uint8)
cl(1434,1172,1456,1203,-26);cl(1214,1172,1229,1203,20)
cv2.imwrite(S+'left-table-3c.png',g)
back(S+'s7.png',[740,640,1140,865],S+'left-table-3c.png',S+'s8.png',[[(888,720),(1086,690),(1088,840),(1076,852),(1040,855),(960,858),(857,862),(856,846),(872,836),(882,800)]],f=5)
c=PLAN['MB1-right-table']['crop'];t=PLAN['MB1-right-table']['prompt'].replace('Pitcher and jar stand at the back of the table, the two plates in front of them.','Pitcher and jar stand at the back of the table, the two plates in front of them, all flat on the table top with a narrow dark contact line; one soft shadow of the pitcher and the jar runs to the right, away from the window, on the table and faintly on the wall behind. The plates are seen almost from the side: a thin black disc, its small feet on the wood. The crust of pitcher and jar is matt and fine, not noisy.')
call('right-table',[crop(S+'s8.png',c),S+'MB1-right-table-board.jpg'],t,1)
cv2.imwrite(S+'v.png',np.hstack([cv2.resize(crop(S+'s8.png',[840,700,1100,880]),None,fx=4,fy=4,interpolation=3),cv2.resize(crop(S+'s8.png',[1700,760,1960,940]),None,fx=4,fy=4,interpolation=3)]))
