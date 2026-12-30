from r7 import *
f='mb0';RL=dict(lighten=False,near=3,far=8)
def rack(f,i,B,sd,m=70):
    _,C=cell('X',i,B);x0,y0,x1,y1=bx([sd],None,m);c=C[y0:y1,x0:x1];b=B[y0:y1,x0:x1]
    p=isnet(c[20:-20,20:-20]);p=cv2.copyMakeBorder(p,20,20,20,20,cv2.BORDER_CONSTANT);L=cv2.cvtColor((cv2.GaussianBlur(c,(0,0),.6).clip(0,255)/255).astype(np.float32),cv2.COLOR_BGR2Lab);LB=cv2.cvtColor((cv2.GaussianBlur(b,(0,0),1).clip(0,255)/255).astype(np.float32),cv2.COLOR_BGR2Lab)
    d=np.sqrt(((L-LB)**2).sum(2));lift=np.maximum((L[...,0]-LB[...,0]),(L[...,2]-LB[...,2])*1.4)   # rack is lighter or yellower than floor and wall; its shadow is darker
    a=np.clip((p-.3)/.3,0,1)*np.clip((lift-4)/6,0,1);k=cv2.morphologyEx((a>.4).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3)));n,q,s,_=cv2.connectedComponentsWithStats(k);k=np.isin(q,[j for j in range(1,n) if s[j,4]>25]).astype(np.float32);a=np.clip(cv2.GaussianBlur(k,(0,0),.7)*1.15,0,1)
    M_=np.zeros((H,W),np.float32);M_[y0:y1,x0:x1]=a;item(f,'fixed-rack','magazine-holder',C,B,[sd],(x0,y0,x1,y1),am=M_,z=45,rl=RL)
rack('mb0',0,p0,(2400,1190,2712,1505));rack('mb1',1,p1,(2180,1200,2475,1505))
go(f,'trinket-dish',1,('X',2),E0,[(700,930,822,1003)],m=40);go(f,'planter',0,('K2',4),p0,[(2345,1070,2625,1378)])
f='mb1';go(f,'sill-vase',0,('X',3),p1,[(440,630,560,795)],m=60);go(f,'planter',0,('X',4),p1,[(2355,1090,2640,1415)])
two(f,'bedside-sconces',0,[('L',6),('X',6)],p1,[(980,585,1105,715),(1865,575,2020,735)],how='grab',prior=S0[f,0]|S0[f,1],band=5,smooth=5)
two(f,'bedside-sconces',2,[('C',2),('X',7)],p1,[(975,515,1106,700),(1845,505,2012,735)],how='grab',prior=al(f,'bedside-sconces',2),band=8,thin=True,line=[(1020,560,1040,590),(1908,565,1926,592)])
pickle.dump(dict(OUT),open('o-zz.pkl','wb'));print('DONE')
