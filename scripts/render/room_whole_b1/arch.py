import cv2,numpy as np,sys
R='/home/user/homedesign-app/assets/renders/';A=R+'fb119-rooms-2026-12-18/'
P={'living':R+'living-room/boho/m0b-2026-12-09/plate-PB2.png','mb0':A+'master/plate-mediterranean-master-MB0.jpg','mb1':A+'master/plate-mediterranean-master-MB1.jpg','b2':A+'bath-gemini/plate-mediterranean-bath-B2-t0.jpg','b1':A+'bath-gemini/plate-mediterranean-bath-B1-t0.jpg'}
for a in sys.argv[1:]:
    k,f=a.split(':');p=cv2.resize(cv2.imread(P[k]),(2720,1530),interpolation=3);r=cv2.resize(cv2.imread(f),(2720,1530),interpolation=3)
    g=lambda i:cv2.createCLAHE(3,(8,8)).apply(cv2.cvtColor(i,6))
    s=cv2.SIFT_create(12000);ka,da=s.detectAndCompute(g(p),None);kb,db=s.detectAndCompute(g(r),None)
    m=[x for x,y in cv2.BFMatcher().knnMatch(da,db,k=2) if x.distance<.78*y.distance]
    a1=np.float32([ka[x.queryIdx].pt for x in m]);b1=np.float32([kb[x.trainIdx].pt for x in m]);d=b1-a1;ok=np.abs(d).max(1)<60
    H,i=cv2.estimateAffine2D(a1[ok],b1[ok],ransacReprojThreshold=4);i=i.ravel()>0
    print(k,len(m),'inl',i.sum(),'med shift',np.median(d[ok][i],0).round(1),'p90',np.percentile(np.abs(d[ok][i]),90).round(1),'\n',H.round(4).tolist())
    for gy in range(3): print('   ',[tuple(np.median(d[ok][q],0).round(0).astype(int)) if (q:=(a1[ok][:,0]//680==gx)&(a1[ok][:,1]//510==gy)&i).sum()>3 else '-' for gx in range(4)])
