from go import *
exec(open(S+'67.py').read().split('\n',1)[1])
back(S+'n6.png',[0,0,1290,1290],S+'MB0-window-1.png',S+'n7.png',[[(352,-20),(560,-20),(572,300),(575,985),(520,990),(505,1012),(503,1140),(440,1180),(385,1215),(376,1250),(366,1262),(364,900),(384,500),(392,240),(375,120)]],f=6)
a=cv2.imread(S+'n7.png').astype(np.float32);e=cv2.imread(C71+'med0/e0.png').astype(np.float32);Z=np.load(S+'mb0-masks.npz')['sill_vase'];d=cv2.dilate(Z,np.ones((27,27)));d[905:920]=np.maximum(d[905:920],0)
ring=(cv2.dilate(d,np.ones((25,25)))>0)&(d==0);g=np.clip(a[ring].mean(0)/e[ring].mean(0),.8,1.25);k=cv2.GaussianBlur(d,(0,0),4).astype(np.float32)[...,None]/255;b=a*(1-k)+np.clip(e*g,0,255)*k
j=cv2.imread(S+'pcut/sill1.png',-1);h=int(187*.92);w=round(j.shape[1]*h/j.shape[0]);j=cv2.resize(j,(w,h),interpolation=cv2.INTER_AREA).astype(np.float32);x0,y0=205-w//2,904-h
al=np.zeros((1530,2720),np.float32);al[y0:y0+h,x0:x0+w]=j[...,3]/255;sh=cv2.GaussianBlur(cv2.warpAffine(al,np.float32([[1,0,10],[0,.25,904*.75+3]]),(2720,1530)),(0,0),7)*(1-al);b*=1-.35*sh[...,None];r=np.s_[y0:y0+h,x0:x0+w];b[r]=b[r]*(1-j[...,3:]/255)+j[...,:3]*(j[...,3:]/255);cv2.imwrite(S+'n7in.png',b.clip(0,255).astype(np.uint8));cv2.imwrite(S+'v.png',cv2.resize(crop(S+'n7in.png',[0,600,640,960]),None,fx=2.4,fy=2.4))
