from go import *
# bed from the linen call
src=cv2.imread(S+'MB0-linen-1.png');cv2.imwrite(S+'t.png',src)
BEDP=[[(880,930),(1200,925),(1760,930),(1870,955),(1985,1010),(2090,1090),(2180,1165),(2240,1260),(2300,1370),(2345,1440),(2400,1540),(150,1540),(230,1420),(330,1300),(380,1225),(420,1190),(560,1100),(690,1020),(760,970)]]
back(S+'n1.png',[0,364,2720,1530],S+'t.png',S+'n2.png',BEDP,f=5,gainon=True)
a=cv2.imread(S+'n2.png').astype(np.float32)
g=cv2.resize(cv2.imread(S+'cushion-1.png'),(2576,1438),interpolation=cv2.INTER_AREA);
def P(q): z=np.zeros(g.shape[:2],np.uint8);cv2.fillPoly(z,[np.int32(q)],255);return (cv2.GaussianBlur(z,(0,0),5)>127).astype(np.uint8)
lp=P([(335,272),(385,270),(440,290),(560,330),(640,332),(740,345),(820,345),(1050,318),(1160,292),(1255,284),(1262,300),(1225,420),(1195,520),(1180,570),(1180,880),(600,835),(440,820),(300,798),(155,790),(190,745),(240,670),(255,620),(310,510),(325,420),(333,330)])
rp=P([(1292,305),(1330,310),(1420,350),(1520,388),(1700,400),(1760,418),(2000,405),(2200,385),(2330,362),(2378,368),(2370,395),(2320,500),(2280,620),(2240,800),(2222,950),(2215,1030),(2165,1020),(2060,1005),(1900,965),(1700,935),(1550,915),(1380,915),(1252,800),(1252,555),(1265,480),(1280,400),(1285,340)])
cus=P([(792,475),(830,487),(960,530),(1150,553),(1350,560),(1525,556),(1528,570),(1480,660),(1420,770),(1385,880),(1368,960),(1340,966),(1260,962),(1130,920),(960,885),(760,862),(620,866),(592,862),(640,790),(700,680),(755,580)])
gap=P([(1240,330),(1290,330),(1262,540),(1300,900),(1170,880),(1185,520)]);pil=np.max([lp,rp,cus,gap],0)
H=cv2.getPerspectiveTransform(np.float32([(155,790),(335,270),(2375,365),(2215,1030)]),np.float32([(945,958),(958,772),(1770,778),(1772,968)]))
w=lambda i,f=cv2.INTER_AREA:cv2.warpPerspective(i,H,(2720,1530),flags=f)
q4=cv2.resize(g,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA);c4=(cv2.resize(cv2.dilate(cus,np.ones((25,25))),(644,360))>0).astype(np.uint8);c4[225:,]=0 if 0 else c4[225:,];f4=cv2.resize(cv2.inpaint(q4,c4,6,cv2.INPAINT_NS),(2576,1438),interpolation=cv2.INTER_CUBIC);ks=cv2.GaussianBlur(cv2.dilate(cus,np.ones((21,21)))*255,(0,0),4)[...,None]/255.;gp=(g*(1-ks)+f4*ks).astype(np.uint8)
G=w(gp).astype(np.float32);Hp=H;Sc=np.float32([[.895,0,1320*(1-.895)],[0,.93,975*(1-.93)+6],[0,0,1]]);GC=cv2.warpPerspective(g,Sc@Hp,(2720,1530),flags=cv2.INTER_AREA).astype(np.float32);P_=cv2.GaussianBlur(w(pil*255,1),(0,0),1).astype(np.float32)[...,None]/255;C_=cv2.GaussianBlur(cv2.warpPerspective(cus*255,Sc@Hp,(2720,1530)),(0,0),1).astype(np.float32)[...,None]/255
# old pillows and cushion out: headboard runs down behind
m0=cv2.imread(S+'m0.png').astype(np.float32);Z=np.load(S+'mb0-masks.npz');old=cv2.dilate(np.maximum(Z['pillowcases'],Z['cushions']),np.ones((13,13)));hb=np.zeros_like(old);cv2.fillPoly(hb,[np.int32([(890,760),(1826,760),(1826,948),(890,948)])],255);od=cv2.bitwise_and(old,hb)
strip=a[728:766,884:1826];t=cv2.resize(strip[6:34],(942,190),interpolation=cv2.INTER_CUBIC);hbp=a.copy();hbp[760:950,884:1826]=t*np.linspace(1,.8,190)[:,None,None];k=cv2.GaussianBlur(od,(0,0),2).astype(np.float32)[...,None]/255;b=a*(1-k)+hbp*k
# duvet edge in front of the pillows, where the old cushion lay: linen from beside it
cu=cv2.dilate(Z['cushions'],np.ones((15,15)));fr=np.zeros_like(cu);cv2.fillPoly(fr,[np.int32([(1180,944),(1560,944),(1560,1020),(1180,1020)])],255);q=cv2.bitwise_and(cu,fr);b=cv2.inpaint(b.clip(0,255).astype(np.uint8),q,9,cv2.INPAINT_TELEA).astype(np.float32)
bed=np.zeros_like(cu);cv2.fillPoly(bed,[np.int32([(870,952),(1100,944),(1400,946),(1766,950),(1860,965),(1860,1100),(870,1100)])],255);bd=cv2.GaussianBlur(bed,(0,0),2).astype(np.float32)[...,None]/255
sh=cv2.GaussianBlur(P_[...,0],(0,0),14)[...,None]*(1-P_)*(1-bd);b=b*(1-.35*sh);P2=P_*(1-bd);o=b*(1-P2)+G*P2
s2=cv2.GaussianBlur(cv2.warpAffine(C_[...,0],np.float32([[1,0,8],[0,1,7]]),(2720,1530)),(0,0),6)[...,None]*(1-C_);o=o*(1-.4*s2*bd);o=o*(1-C_)+GC*C_
cv2.imwrite(S+'n2in.png',o.clip(0,255).astype(np.uint8));cv2.imwrite(S+'v.png',cv2.resize(crop(S+'n2in.png',[840,680,1880,1100]),None,fx=2,fy=2))
