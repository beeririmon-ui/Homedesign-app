from go import *
n=cv2.imread(S+'n11in.png').astype(np.float32)
# the ledge piece beside the tree: the straight ledge runs on, leaves stay
g=n.mean(2);ref=n[636:722,2400:2455].mean(1,keepdims=True);r=np.s_[636:722,2456:2560];lf=cv2.dilate((cv2.cvtColor(n[r].astype(np.uint8),6)<120).astype(np.uint8),np.ones((3,3)));k=(1-cv2.GaussianBlur(lf.astype(np.float32),(0,0),1.2));w=np.clip((np.arange(2456,2560)-2456)/6.,0,1)*np.clip((2545-np.arange(2456,2560))/35.,0,1);k=(k*w[None])[...,None]
gr=n[636:722,2352:2456]-cv2.GaussianBlur(n[636:722,2352:2456],(0,0),8);n[r]=n[r]*(1-k)+(ref+gr)*k;cv2.imwrite(S+'n11b.png',n.clip(0,255).astype(np.uint8))
back(S+'n11b.png',[1870,680,2720,1530],S+'MB0-corner-2.png',S+'n12a.png',[[(2226,735),(2790,735),(2790,1600),(2420,1600),(2345,1430),(2290,1330),(2262,1262),(2226,1180)]],f=7)
n=cv2.imread(S+'n12a.png').astype(np.float32)
n[1516:]=n[1501:1515][::-1] if 0 else n[2*1515-1529:1515][::-1]  # the last rows mirrored: no smear at the picture edge
n[:]=n
# seam beside the table
r=np.s_[1085:1150,2226:2262];b=cv2.GaussianBlur(n,(0,0),sigmaX=3,sigmaY=14);z=np.zeros((1530,2720),np.float32);z[1095:1142,2222:2262]=1;z=cv2.GaussianBlur(z,(0,0),4)[...,None];n=n*(1-z)+b*z
A=cv2.cvtColor(n/255,cv2.COLOR_BGR2LAB);M=cv2.cvtColor(cv2.imread(R+'assets/renders/room-real-med-master-2027-01-01/mb1--v2.png').astype(np.float32)/255,cv2.COLOR_BGR2LAB)
md=lambda I,x0,y0,x1,y1:np.round(np.median(I[y0:y1,x0:x1].reshape(-1,3),0),1)
print('linen MB1 foot',md(M,600,1040,900,1180),'edge',md(M,1250,900,1400,915),'| MB0 foot',md(A,600,1280,1100,1480),'edge',md(A,900,960,1100,1000),'edgeR',md(A,1600,965,1800,1000),'left',md(A,300,1330,380,1450))
print('vase MB1',md(M,930,785,962,800),md(M,1595,560,1625,575),'MB0',md(A,640,900,670,930),md(A,1690,600,1725,625),'towel red? pillow MB1',md(M,1560,800,1640,850),'MB0',md(A,1560,830,1700,900),'cush',md(M,1380,820,1430,860),md(A,1400,890,1450,930))
cv2.imwrite(S+'n12.png',n.clip(0,255).astype(np.uint8));cv2.imwrite(S+'v2.jpg',n.clip(0,255).astype(np.uint8),[1,93])
