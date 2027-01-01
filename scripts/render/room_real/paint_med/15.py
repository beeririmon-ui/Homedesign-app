from go import *
c=[560,590,1240,972]
# jar and curtain first, without the table
back(S+'s6b.png',c,S+'left-table-1.png',S+'s7.png',[[(612,640),(722,640),(722,790),(612,790)],[(760,640),(868,640),(872,836),(858,846),(856,889),(810,897),(756,903)]],f=8)
# vase body above its foot too
back(S+'s7.png',c,S+'left-table-1.png',S+'s7b.png',[[(918,728),(973,728),(973,770),(970,800),(960,812),(966,827),(918,827)]],f=3)
b=cv2.imread(S+'left4-board.jpg');tl=b[20:600,1310:1790];q=np.full((620,620,3),205,np.uint8);w=cv2.resize(tl,(520,170),interpolation=cv2.INTER_AREA);q[225:395,50:570]=w
g=np.hstack([b[:,:1240],q]);cv2.imwrite(S+'left3-board.jpg',g,[1,93])
c2=[740,640,1140,865];cv2.imwrite(S+'v.png',np.vstack([cv2.resize(crop(S+'s7b.png',c2),(1860,1046),interpolation=3),g]))
