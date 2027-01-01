from go import *
back(S+'n2in.png',[860,650,1860,1212],S+'MB0-pillows-1.png',S+'n3.png',[[(868,728),(1838,728),(1840,945),(1850,960),(1852,1018),(868,1022),(868,945)]],f=10)
a=cv2.imread(S+'n3.png').astype(np.float32);m=cv2.imread(S+'m0.png').astype(np.float32);Z=np.load(S+'mb0-masks.npz')
k=np.max([Z[i] for i in ('bedside_sconces','sill_vase','shelf_vase_left','shelf_vase_right','left_table','bedside_carafe','candle_holders','magazine_holder')],0);k=cv2.GaussianBlur(cv2.dilate(k,np.ones((25,25))),(0,0),4).astype(np.float32)[...,None]/255
bed=cv2.GaussianBlur(cv2.dilate(Z['bed'],np.ones((9,9))),(0,0),2).astype(np.float32)[...,None]/255;k*=1-bed;a=a*(1-k)+m*k;cv2.imwrite(S+'n4.png',a.clip(0,255).astype(np.uint8))
