from go import *
exec(open(S+'77.py').read().split("A=cv2.cvtColor(n/255")[0].replace("gr=n[636:722,2352:2456]-cv2.GaussianBlur(n[636:722,2352:2456],(0,0),8)","gr=0"))
# curtain foot up to the fringe, in one light
cv2.imwrite(S+'n12b.png',n.clip(0,255).astype(np.uint8))
back(S+'n12b.png',[0,0,1290,1290],S+'MB0-window-1.png',S+'n12c.png',[[(368,900),(508,900),(505,1138),(470,1166),(425,1198),(398,1228),(378,1252),(366,1262)]],f=4,gainon=True)
n=cv2.imread(S+'n12c.png').astype(np.float32);A=cv2.cvtColor(n/255,cv2.COLOR_BGR2LAB)
def P(q,f): z=np.zeros((1530,2720),np.uint8);cv2.fillPoly(z,[np.int32(q)],255);return cv2.GaussianBlur(z,(0,0),f).astype(np.float32)/255
fr=((A[...,1]>7)|(A[...,0]<30)).astype(np.float32);ok=1-cv2.GaussianBlur(cv2.dilate(fr,np.ones((3,3))),(0,0),1)
up=P([(700,1030),(770,975),(860,945),(1100,952),(1190,965),(1460,985),(1480,960),(1560,946),(1780,952),(1900,975),(1985,1040),(1940,1030),(740,1030)],4)*ok
for i,t in((1,1.4),(2,9.)):
  lo=cv2.GaussianBlur(A[...,i],(0,0),12);A[...,i]+=(t-lo)*up*.85
si=P([(395,1225),(440,1235),(400,1300),(350,1380),(330,1450),(330,1535),(170,1535),(235,1410),(320,1300)],9)*P([(150,1200),(2720,1200),(2720,1540),(150,1540)],1)
bdm=P([(388,1232),(440,1225),(460,1540),(176,1540),(188,1500),(232,1420),(330,1300)],1.2);si*=bdm
L=A[...,0];lo=cv2.GaussianBlur(L,(0,0),14);A[...,0]=L*(1-si)+(50+.45*(L-60))*si
for i,t in((1,4.5),(2,10.5)): A[...,i]=A[...,i]*(1-si)+t*si
n=(cv2.cvtColor(A,cv2.COLOR_LAB2BGR)*255).clip(0,255);cv2.imwrite(S+'n13.png',n.astype(np.uint8));cv2.imwrite(S+'v.png',crop(S+'n13.png',[100,880,2720,1530]))
