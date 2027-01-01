from p import *
i=cv2.imread(S+'w5.png')
B=dict(curtains=(39,18,484,617),planter=(749,1060,909,1256),basket=(891,1089,1053,1276),pendant=(1395,0,1636,281),
**{'accent-sconces':(1219,498,2143,661),'wall-decor':(2267,575,2454,745),'cushion-rust':(1236,897,1492,1108),'cushion-green':(1382,968,1630,1107),'cushion-cream':(1846,924,2120,1138),'sofa-cover':(1230,942,1836,1196),'throw':(1900,1036,2244,1398),'table-runner':(1120,1180,1443,1450),'tray':(1648,1210,1867,1279),'bowl':(1673,1192,1845,1254),'candle-holders':(1458,1084,1583,1229)})
if __name__=='__main__':
  d=np.abs(i.astype(int)-cv2.imread(S+'cur11.png')).max(2);n,_,st,_=cv2.connectedComponentsWithStats(cv2.dilate((d>2).astype(np.uint8),np.ones((15,15))));print([s.tolist() for s in st[1:] if s[4]>60])
  o=i.copy()
  for k,(a,b,c,e) in B.items(): cv2.rectangle(o,(a,b),(c,e),(0,0,255),1)
  t=[]
  for n in B:
    a,b,c,e=B[n];p=14;q=o[max(0,b-p):e+p,max(0,a-p):c+p];z=min(470/q.shape[1],400/q.shape[0]);q=cv2.resize(q,None,fx=z,fy=z,interpolation=cv2.INTER_AREA if z<1 else cv2.INTER_CUBIC);t.append(cv2.copyMakeBorder(q,0,400-q.shape[0],0,470-q.shape[1],cv2.BORDER_CONSTANT))
  cv2.imwrite(S+'v.jpg',np.vstack([np.hstack(t[j:j+5]) for j in(0,5,10)]));see('w5.png',(0,0,2720,1530),'full.jpg',2400)
