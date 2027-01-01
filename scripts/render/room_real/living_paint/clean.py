from p import *
i=cv2.imread(S+'cur9.png').astype(np.float32)
def flat(i,box,core,deg=2,sg=16,thr=None,st=1.0,tol=16,lf=0):
  x0,y0,x1,y1=box;c=i[y0:y1,x0:x1].copy();h,w=c.shape[:2];yy,xx=np.mgrid[0:h,0:w];X=xx/w*2-1;Y=yy/h*2-1
  sat=c.max(2)-c.min(2);lum=c.mean(2);wall=((sat<38)&(lum>112)&(c[...,1]-c[...,2]<14)).astype(np.uint8)
  wall=cv2.erode(wall,np.ones((9,9))) if not lf else cv2.erode((1-(((c[...,1]>c[...,2]-4)&(sat>26))|(lum<100)).astype(np.uint8)),np.ones((9,9)))
  m=np.zeros((h,w),np.uint8);cv2.fillPoly(m,[np.int32(core)-[x0,y0]],255);a=cv2.GaussianBlur(m,(0,0),14)/255.
  B=np.stack([X**p*Y**q for p in range(deg+1) for q in range(deg+1-p)],-1)
  fit=(wall>0)&(cv2.dilate(m,np.ones((15,15)))==0);o=c.copy();W=wall.astype(np.float32);den=cv2.GaussianBlur(W,(0,0),sg)
  for k in range(3):
    f=fit.copy()
    for _ in range(4):
      q=np.linalg.lstsq(B[f],c[...,k][f],rcond=None)[0];r=c[...,k]-B@q;f=fit&(abs(r)<tol)
    mod=B@q;low=cv2.GaussianBlur(c[...,k]*W,(0,0),sg)/np.maximum(den,1e-3)
    al=a*st*np.clip(den*3,0,1)*cv2.GaussianBlur(W,(0,0),1.5)
    o[...,k]=c[...,k]+al*(mod-low)
  print(fit.sum(),den[a>.5].min());i[y0:y1,x0:x1]=o.clip(0,255);return i
i=flat(i,(594,520,750,1010),[(600,600),(700,600),(748,690),(748,800),(690,840),(600,840)],sg=12,lf=1,st=.9)
i=flat(i,(1994,440,2330,950),[(2020,655),(2130,655),(2150,690),(2240,655),(2235,800),(2150,840),(2020,840)],sg=14)
cv2.imwrite(S+'cur10.png',i.clip(0,255).astype(np.uint8))
a,b=[cv2.imread(S+x) for x in('cur9.png','cur10.png')]
f=lambda q:np.hstack([cv2.resize(q[520:1100,580:1080],(700,812)),cv2.resize(q[420:940,1950:2500],(860,812))])
cv2.imwrite(S+'v.jpg',np.vstack([f(a),f(b)]))
