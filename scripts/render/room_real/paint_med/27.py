from go import *
a=cv2.cvtColor(cv2.imread(S+'s10.png').astype(np.float32)/255,cv2.COLOR_BGR2LAB);L=a[...,0]
w=np.zeros(L.shape,np.uint8);cv2.fillPoly(w,[np.int32([(2016,880),(2400,880),(2440,1200),(2428,1180),(2425,1250),(2380,1252),(2200,1222),(2140,1215),(2016,1196)])],1)
h=np.zeros(L.shape,np.uint8);cv2.fillPoly(h,[np.int32([(2150,1345),(2145,1230),(2160,1160),(2178,1100),(2190,1060),(2230,1030),(2285,1022),(2340,1045),(2372,1090),(2388,1140),(2390,1345)])],1);h=cv2.dilate(h,np.ones((7,7)))
g=(w>0)&(h==0)&(L>20)&(a[...,1]<30);m=g.astype(np.float32);t=np.zeros(L.shape,bool);t[880:1010,2300:2400]=1;t&=g;ref=np.array([np.median(a[...,i][t]) for i in (1,2)]);print('wall ab',ref)
n=cv2.GaussianBlur(m,(0,0),18)+1e-4;s=cv2.GaussianBlur(cv2.erode(m,np.ones((3,3))),(0,0),2.5)*.8
for i in (1,2):
  lo=cv2.GaussianBlur(a[...,i]*m,(0,0),18)/n;x=(np.arange(2720)-2016)/384.;tg=ref[i-1]+(3.5 if i==2 else .6)*np.clip(1-x,0,1);a[...,i]+=(tg[None]-lo)*s
o=(cv2.cvtColor(a,cv2.COLOR_LAB2BGR)*255).clip(0,255).round().astype(np.uint8);b=cv2.imread(S+'s10.png');k=cv2.GaussianBlur(w.astype(np.float32),(0,0),12)[...,None];o=(b*(1-k)+o*k).astype(np.uint8);cv2.imwrite(S+'s11.png',o)
cv2.imwrite(S+'v.png',cv2.resize(crop(S+'s11.png',[1940,780,2720,1320]),None,fx=2,fy=2,interpolation=3))
