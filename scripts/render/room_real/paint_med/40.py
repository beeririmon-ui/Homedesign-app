from go import *
# Q1 input: the old cushion out (linen pillow behind rebuilt roughly), the same cushion at 0.82 on its own foot, leaning a little
O=R+'assets/renders/room-real-med-master-2027-01-01/';a=cv2.imread(O+'mb1.png');s=a.copy().astype(np.float32)
g=np.zeros((1530,2720),bool);m=np.zeros(g.shape,np.uint8);cv2.fillPoly(m,[np.int32([(1235,750),(1262,757),(1300,766),(1380,768),(1440,767),(1488,764),(1480,790),(1467,820),(1455,858),(1446,896),(1400,896),(1350,893),(1270,883),(1185,873),(1200,838),(1215,805)])],1)
# behind: left pillow, gap, right pillow, from the drawn outlines
def fill(poly,src,col=None):
  q=np.zeros(g.shape,np.uint8);cv2.fillPoly(q,[np.int32(poly)],255);k=cv2.GaussianBlur(q,(0,0),1.2).astype(np.float32)[...,None]/255;k=k*(cv2.GaussianBlur(cv2.dilate(m,np.ones((9,9))).astype(np.float32),(0,0),1)[...,None]);return k,src
pl=np.median(a[738:752,1260:1330].reshape(-1,3),0);pr=np.median(a[790:860,1500:1530].reshape(-1,3),0);dk=np.float32((24,30,44));ln=np.median(a[890:900,1200:1400].reshape(-1,3),0);print(pl,pr,ln)
old=s.copy()
for poly,c in [([(1170,740),(1500,740),(1500,905),(1170,905)],dk),([(1170,740),(1390,725),(1380,800),(1350,872),(1342,884),(1170,875)],pl),([(1400,725),(1500,740),(1500,905),(1380,893),(1386,860),(1405,790)],pr),([(1170,874),(1342,883),(1500,898),(1500,910),(1170,910)],ln)]:
  k,_=fill(poly,None);s=s*(1-k)+np.float32(c)*k
M=cv2.getRotationMatrix2D((1330,886),-3,.82);M[1,2]+=3
c=cv2.warpAffine(old,M,(2720,1530),flags=cv2.INTER_CUBIC);al=cv2.warpAffine(cv2.GaussianBlur(cv2.erode(m,np.ones((3,3))).astype(np.float32),(0,0),.8),M,(2720,1530))
sh=cv2.GaussianBlur(cv2.warpAffine(al,np.float32([[1,0,7],[0,1,5]]),(2720,1530)),(0,0),6)[...,None];s*=1-.35*sh*(1-al[...,None]);s=s*(1-al[...,None])+c*al[...,None]
ys,xs=np.where(al>.5);print('now',xs.min(),ys.min(),xs.max(),ys.max());cv2.imwrite(S+'q1.png',s.clip(0,255).astype(np.uint8));cv2.imwrite(S+'v.png',cv2.resize(s[680:960,1060:1740].clip(0,255).astype(np.uint8),None,fx=2.4,fy=2.4,interpolation=3))
