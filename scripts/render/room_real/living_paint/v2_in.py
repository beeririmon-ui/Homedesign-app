from p import *
i=cv2.imread(S+'cur11.png');f=i.astype(np.float32)
# throw: weave removed, folds kept
hsv=cv2.cvtColor(i,cv2.COLOR_BGR2HSV);m=((hsv[...,0]<16)&(hsv[...,1]>95)).astype(np.uint8);z=np.zeros_like(m);cv2.fillPoly(z,[np.int32([(1905,1385),(1890,1355),(1985,1150),(2085,1065),(2150,1030),(2210,1040),(2235,1100),(2250,1360),(2235,1400)])],1)
m=cv2.morphologyEx(m*z,cv2.MORPH_CLOSE,np.ones((9,9)));m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((7,7)));cv2.imwrite(S+'mask-throw.png',m*255)
M=m.astype(np.float32);sm=cv2.GaussianBlur(f*M[...,None],(0,0),3.2)/np.maximum(cv2.GaussianBlur(M,(0,0),3.2),.05)[...,None]
fr=np.zeros_like(M);fr[1330:]=0;k=cv2.GaussianBlur(cv2.erode(m,np.ones((5,5))).astype(np.float32),(0,0),1.5);low=np.clip((1362-np.arange(1530))/16,0,1)[:,None];k=(k*low)[...,None]
t=f*(1-k)+sm*k;cv2.imwrite(S+'tt.png',t.clip(0,255).astype(np.uint8))
# lamp R
x0,y0,x1,y1=1990,440,2275,800;c=f[y0:y1,x0:x1].copy();h,w=c.shape[:2]
sat=c.max(2)-c.min(2);lamp=((sat>62)|(c.mean(2)<95)).astype(np.uint8);lz=np.zeros_like(lamp);cv2.fillPoly(lz,[np.int32([(2034,495),(2120,495),(2126,530),(2146,600),(2140,632),(2066,632),(2062,595),(2095,550),(2040,545)])-[x0,y0]],1);lamp=cv2.morphologyEx(lamp*lz,cv2.MORPH_CLOSE,np.ones((5,5)));lz=cv2.dilate(lz,np.ones((5,5)))
yy,xx=np.mgrid[0:h,0:w];B=np.stack([np.ones((h,w)),xx/w,yy/h,(xx/w)*(yy/h)],-1)
ft=(lz==0)&((yy<35)|(yy>h-45)|(xx>w-20))&(c.mean(2)>150);mod=np.stack([B@np.linalg.lstsq(B[ft],c[...,j][ft],rcond=None)[0] for j in range(3)],-1)
nz=cv2.GaussianBlur(np.random.default_rng(2).normal(0,1,(h,w)).astype(np.float32),(0,0),.9)[...,None]*2
W=mod+nz
full=cv2.morphologyEx(lamp,cv2.MORPH_CLOSE,np.ones((3,3))).astype(np.float32);fs=full.copy();fs[:,:2072-x0]=0;shd=cv2.warpAffine(fs,np.float32([[1,0,80],[0,1,18]]),(w,h));cv2.fillPoly(shd,[np.int32([(2062,518),(2160,530),(2160,545),(2062,533)])-[x0,y0]],1.);shd=cv2.GaussianBlur(shd,(0,0),1.6)[...,None];W*=1-.17*shd
d=np.hypot(xx-(2105-x0),yy-(606-y0));halo=np.exp(-(d/62)**2)[...,None];W=W+halo*np.array([10,24,34])
a=np.zeros((h,w),np.float32);a[14:-14,14:-14]=1;a=cv2.GaussianBlur(a,(0,0),6)[...,None];l=cv2.GaussianBlur(lamp.astype(np.float32),(0,0),.7)[...,None]
o=f.copy();r=c*(1-a)+W*a;o[y0:y1,x0:x1]=r*(1-l)+c*l;cv2.imwrite(S+'tl.png',o.clip(0,255).astype(np.uint8));see('cur11.png',(1160,500,1390,720),'ref-light.jpg',900)
# chambersticks
o=f.copy();al=np.zeros(f.shape[:2],np.uint8)
g=f[1180:1245,1440:1600];obj=((g[...,2]-g[...,0]>48)).astype(np.uint8);obj=cv2.morphologyEx(obj,cv2.MORPH_OPEN,np.ones((4,4)));ob=np.zeros(f.shape[:2],np.uint8);ob[1180:1245,1440:1600]=obj
band=np.zeros_like(ob);cv2.fillPoly(band,[np.int32([(1440,1193),(1600,1197),(1605,1245),(1440,1235)])],1)
er=band&(1-cv2.dilate(ob,np.ones((3,3))));tb=f[1180:1245,1605:1640].mean(1) # clean rows right of them
col=np.zeros_like(f);col[1180:1245]=tb[:,None]
# boards slope: shift rows
for x in range(1440,1600):
  dy=int(round((1622-x)*.045));yy_=np.clip(np.arange(1180,1245)+dy-1180,0,64);col[1180:1245,x]=tb[yy_]
sh=np.zeros(f.shape[:2],np.float32)
for cx,cy in((1490,1206),(1553,1219)):
  cv2.ellipse(sh,(cx+14,cy+4),(34,8),4,0,360,1,-1);cv2.fillPoly(sh,[np.int32([(cx+8,cy-5),(cx+92,cy+9),(cx+92,cy+14),(cx+8,cy+3)])],1)
sh=cv2.GaussianBlur(sh,(0,0),2)[...,None];b2=cv2.GaussianBlur(band.astype(np.float32),(0,0),2)[...,None]
tab=f*(1-b2)+col*b2;top=(np.arange(1530)>1196)[:,None,None];tab=np.where(top,tab*(1-.38*sh),tab)
k=cv2.GaussianBlur(cv2.dilate(ob,np.ones((2,2))).astype(np.float32),(0,0),.7);k[:1196]=1;k=k[...,None]
cv2.imwrite(S+'tc.png',(tab*(1-k)+f*k).clip(0,255).astype(np.uint8))
u=[]
for n,bx in(('tt.png',(1860,1000,2300,1420)),('tl.png',(1980,430,2400,830)),('tc.png',(1420,1070,1680,1318))):
  q=cv2.imread(S+n)[bx[1]:bx[3],bx[0]:bx[2]];u.append(cv2.resize(q,(760,725),interpolation=cv2.INTER_CUBIC))
cv2.imwrite(S+'v.jpg',np.hstack(u))
r=cv2.imread('../ref/sofa-cover-cj-cotton-muslin-fringe/sku-CJYD205807508HS.jpg')
cv2.imwrite(S+'ref-weave.jpg',cv2.resize(r[440:705,330:540],None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC))
