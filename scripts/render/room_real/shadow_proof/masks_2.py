"""MB1 product masks, step 2 of 2: seeded grabCut (sure foreground / background boxes read on a x3 overlay). See masks_1.py."""
import cv2,numpy as np
R='/home/user/homedesign-app/assets/renders/room-real-med-master-2027-01-01/'
a=cv2.imread(R+'mb1--v2.png');M=dict(np.load('masks1.npz'))
def gc(k,box,fg=(),bg=(),pf=(),it=8):
  x0,y0,x1,y1=box;p=16;X0,Y0,X1,Y1=x0-p,y0-p,x1+p,y1+p;c=a[Y0:Y1,X0:X1];m=np.full(c.shape[:2],cv2.GC_BGD,np.uint8);m[p-4:-p+4,p-4:-p+4]=cv2.GC_PR_BGD
  for v,L in((cv2.GC_PR_FGD,pf),(cv2.GC_FGD,fg),(cv2.GC_BGD,bg)):
    for (u0,v0,u1,v1) in L: m[max(v0-Y0,0):v1-Y0,max(u0-X0,0):u1-X0]=v
  cv2.grabCut(c,m,None,np.zeros((1,65)),np.zeros((1,65)),it,cv2.GC_INIT_WITH_MASK);mm=((m==1)|(m==3)).astype(np.uint8)*255
  mm=cv2.morphologyEx(mm,cv2.MORPH_OPEN,np.ones((3,3)));n,lab,st,_=cv2.connectedComponentsWithStats(mm);mm=(lab==1+st[1:,4].argmax()).astype(np.uint8)*255
  F=np.zeros(a.shape[:2],np.uint8);F[Y0:Y1,X0:X1]=mm;M[k]=F;print(k,int((mm>0).sum()))
gc('pitcher',[1793,779,1872,908],fg=[(1800,807,1853,897),(1817,785,1840,803),(1864,796,1866,810)],bg=[(1851,795,1858,806),(1862,842,1869,868),(1860,873,1872,905),(1806,909,1848,913)],pf=[(1796,800,1858,905),(1808,780,1868,800),(1860,788,1868,822)])
gc('jar',[1868,836,1942,914],fg=[(1887,850,1926,900),(1889,839,1921,848)],bg=[(1937,908,1952,918),(1866,836,1876,846),(1870,915,1945,922),(1862,842,1869,868)],pf=[(1876,846,1936,908)])
gc('nvase',[919,732,974,836],fg=[(936,737,958,743),(941,750,952,782),(930,788,964,802),(938,806,956,830)],bg=[(925,836,1000,846),(905,728,918,820),(978,760,990,820)],pf=[(924,734,970,833)])
gc('sill',[624,656,710,766],fg=[(640,680,690,750),(645,662,688,672)],pf=[(626,668,642,690),(632,660,700,764)],bg=[(600,640,622,770)])
np.savez_compressed('masks1.npz',**M)
for n,(x0,y0,x1,y1) in dict(shelf=[1220,460,1700,650],right=[1720,740,1980,950],left=[580,620,1060,880]).items():
  c=a[y0:y1,x0:x1].copy()
  for k,F in M.items():
    cn,_=cv2.findContours(F[y0:y1,x0:x1],cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE);cv2.drawContours(c,cn,-1,(0,0,255),1)
  cv2.imwrite('m_'+n+'.jpg',cv2.resize(c,None,fx=3,fy=3,interpolation=cv2.INTER_NEAREST),[1,88])
