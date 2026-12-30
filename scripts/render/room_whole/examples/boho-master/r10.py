from r7 import *
f='mb0';RL=dict(lighten=False,near=3,far=8)
def rack(f,i,B,sd,m=70,t0=4,p0_=.3):
    _,C=cell('X',i,B);x0,y0,x1,y1=bx([sd],None,m);c=C[y0:y1,x0:x1];b=B[y0:y1,x0:x1]
    p=isnet(c[20:-20,20:-20]);p=cv2.copyMakeBorder(p,20,20,20,20,cv2.BORDER_CONSTANT);L=cv2.cvtColor((cv2.GaussianBlur(c,(0,0),.6).clip(0,255)/255).astype(np.float32),cv2.COLOR_BGR2Lab);LB=cv2.cvtColor((cv2.GaussianBlur(b,(0,0),1).clip(0,255)/255).astype(np.float32),cv2.COLOR_BGR2Lab)
    d=np.sqrt(((L-LB)**2).sum(2));lift=np.maximum((L[...,0]-LB[...,0]),(L[...,2]-LB[...,2])*1.4)   # rack is lighter or yellower than floor and wall; its shadow is darker
    a=np.clip((p-p0_)/.3,0,1)*np.clip((lift-t0)/4,0,1);k=cv2.morphologyEx((a>.4).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3)));n,q,s,_=cv2.connectedComponentsWithStats(k);k=np.isin(q,[j for j in range(1,n) if s[j,4]>25]).astype(np.float32);a=np.clip(cv2.GaussianBlur(k,(0,0),.7)*1.15,0,1)
    M_=np.zeros((H,W),np.float32);M_[y0:y1,x0:x1]=a;item(f,'fixed-rack','magazine-holder',C,B,[sd],(x0,y0,x1,y1),am=M_,z=45,rl=RL)
rack('mb0',0,p0,(2400,1190,2712,1505),t0=1.2,p0_=.12)
q=OUT['mb0','fixed-rack','magazine-holder'];pickle.dump({('mb0','fixed-rack','magazine-holder'):q},open('o-zzz.pkl','wb'));print('DONE')
