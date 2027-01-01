from go import *
n=cv2.imread(S+'n13.png').astype(np.float32)
# turned edge of the duvet and the curtain foot from take 2
def part(src,box,polys,out,f): back(src,box,S+'MB0-linen-2.png',out,polys,f=f)
part(S+'n13.png',[0,376,2720,1530],[[(700,1028),(760,980),(850,948),(1000,953),(1180,962),(1200,972),(1440,990),(1480,975),(1560,950),(1780,955),(1900,985),(1970,1030),(1900,1026),(1400,1030),(800,1028)]],S+'n14a.png',5)
n=cv2.imread(S+'n14a.png').astype(np.float32)
# lowest rows: the real lower rows of the linen call, squeezed a little, instead of a mirror
g=cv2.resize(cv2.imread(S+'MB0-linen-1.png'),(2720,1166),interpolation=cv2.INTER_AREA).astype(np.float32);yy=np.arange(1390,1530,dtype=np.float32)-364;sy=np.where(yy<1026,yy*1.012-6.96,np.interp(yy,[1026,1165],[1026*1.012-6.96,1165]));mx,my=np.meshgrid(np.arange(2720,dtype=np.float32),sy.astype(np.float32));st=cv2.remap(g,mx,my,cv2.INTER_CUBIC)
z=np.zeros((1530,2720),np.uint8);cv2.fillPoly(z,[np.int32([(360,1400),(2300,1400),(2350,1470),(2375,1540),(300,1540),(330,1460)])],255);k=cv2.GaussianBlur(z,(0,0),12).astype(np.float32)[1390:,:,None]/255;k*=np.clip((np.arange(1390,1530)-1396)/25.,0,1)[:,None,None]
gn=(n[1395:1420,700:1900].mean((0,1))/st[5:30,700:1900].mean((0,1)));n[1390:]=n[1390:]*(1-k)+np.clip(st*gn,0,255)*k
m0=cv2.imread(S+'m0.png').astype(np.float32);fl=np.zeros((1530,2720),np.uint8);cv2.fillPoly(fl,[np.int32([(-10,1500),(165,1500),(150,1540),(-10,1540)]),np.int32([(2425,1500),(2730,1500),(2730,1540),(2450,1540)])],255);q=cv2.GaussianBlur(fl,(0,0),4).astype(np.float32)[...,None]/255
gm=n[1460:1498,2480:2700].mean((0,1))/m0[1460:1498,2480:2700].mean((0,1));n=n*(1-q)+np.clip(m0*gm,0,255)*q
cv2.imwrite(S+'n14.png',n.clip(0,255).astype(np.uint8));cv2.imwrite(S+'v.png',np.vstack([cv2.resize(crop(S+'n14.png',[100,1150,1400,1530]),(1950,570)),cv2.resize(crop(S+'n14.png',[1420,1150,2720,1530]),(1950,570)),cv2.resize(crop(S+'n14.png',[640,900,1940,1060]),(1950,240))]))
