from go import *
c=[190,50,1060,920]
back(S+'s5.png',c,S+'window-1.png',S+'s6.png',[[(742,92),(900,125),(905,840),(858,850),(852,905),(735,900),(735,640),(726,640),(726,790),(600,790),(600,630),(735,630)]],f=12)
a=cv2.imread(S+'s5.png');b=cv2.imread(S+'s6.png')
cv2.imwrite(S+'v.png',np.hstack([cv2.resize(i[560:960,580:1080],None,fx=2,fy=2,interpolation=3) for i in (a,b)]))
cv2.imwrite(S+'v2.png',b[60:960,560:1160])
