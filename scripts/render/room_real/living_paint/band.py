from p import *
b=cv2.imread(S+'cur10.png').astype(np.float32);x0,y0,x1,y1=box=(580,560,1100,852)
q=cv2.resize(cv2.imread(S+'M0B-plants-3.png'),(520,292),interpolation=cv2.INTER_AREA).astype(np.float32)
ct=b[562:582,640:725].reshape(-1,3).mean(0);cb=b[896:925,638:656].reshape(-1,3).mean(0);print(ct,cb)
H0,H1=560,905;X0,X1=600,760
Y=np.arange(H0,H1);t=np.clip((Y-572)/(905-572),0,1)[:,None,None];mod=ct*(1-t)+cb*t;mod=np.repeat(mod,X1-X0,1).astype(np.float32)
src=b[H0:H1,X0:X1].copy();n=y1-4-H0
Q=q[0:n,X0-x0:X1-x0]
# row gain: open wall columns of q -> model
rg=mod[:n,40:60]/cv2.GaussianBlur(Q[:,36:66],(0,0),12).mean(1,keepdims=True);Qm=Q*rg.mean(1,keepdims=True)
new=mod.copy();rng=np.random.default_rng(1);new+=cv2.GaussianBlur(rng.normal(0,1,new.shape[:2]).astype(np.float32),(0,0),.8)[...,None]*2.2
r=np.clip((n-14-np.arange(H1-H0))/14,0,1)[:,None,None].astype(np.float32);pad=np.zeros_like(new);pad[:n]=Qm;tgt=pad*r+new*(1-r)
s=src.max(2)-src.min(2);leaf=(((src[...,1]>src[...,2]+3)&(s>30))|(src.mean(2)<92)).astype(np.uint8);leaf=cv2.morphologyEx(leaf,cv2.MORPH_OPEN,np.ones((3,3)))
leaf_soft=cv2.GaussianBlur(cv2.dilate(leaf,np.ones((5,5))).astype(np.float32),(0,0),1.2)
m=np.zeros(src.shape[:2],np.uint8);cv2.fillPoly(m,[np.int32([(626,584),(745,584),(745,852),(722,900),(626,900)])-[X0,H0]],255)
a=cv2.GaussianBlur(m,(0,0),7)/255.
# above the crop's lower end q holds the repainted leaves itself; below it keep the old leaves
keep=leaf_soft*(1-r[...,0]);a=(a*(1-keep))[...,None]
a[:, :30]*=np.clip((np.arange(30)-22)/8,0,1)[None,:,None]
b[H0:H1,X0:X1]=src*(1-a)+tgt*a
cv2.imwrite(S+'cur11.png',b.clip(0,255).astype(np.uint8));see('cur11.png',(560,500,1100,1000),w=1600)
