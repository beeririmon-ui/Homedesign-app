from r7 import *
O=load_all();f='mb0';ex=big([T0],61)
b=tuple(json.load(open('tr.json')));C=p0.copy();r=cv2.resize(cv2.imread('r-tr.png'),(b[2]-b[0],b[3]-b[1]),interpolation=cv2.INTER_AREA);C[b[1]:b[3],b[0]:b[2]]=r;e=fit(p0,C,b,m=0,thr=26,verbose='tray');C=p0.copy();C[b[1]:b[3],b[0]:b[2]]=e
item(f,'nightstand-tray',opt_(f,'nightstand-tray',1),C,p0,[(625,955,822,1010)],(585,900,850,1023),fade=30,z=Z['nightstand-tray'],how='isnet')
g=whole(f,'r-throwf.png',E0,(330,960,2400,1530),ex=ex) if 0 else None
x=(330,960,2400,1530);o=E0.copy();o[x[1]:x[3],x[0]:x[2]]=fit(E0,load('r-throwf.png'),x,ex,verbose='throw');G=cell('R',0,E0,ex)[1]
lab=lambda i:cv2.cvtColor((i.clip(0,255)/255).astype(np.float32),cv2.COLOR_BGR2Lab)
A1,A2=lab(o),lab(G);bl=lambda i:cv2.GaussianBlur(i,(0,0),10)
R=A1.copy();R[...,1:]+=bl(A2[...,1:])-bl(A1[...,1:]);R[...,0]+=.6*(bl(A2[...,0])-bl(A1[...,0]));R=cv2.cvtColor(R,cv2.COLOR_Lab2BGR)*255
item(f,'throw',opt_(f,'throw',0),R,p0,[(380,1000,2350,1490)],(330,960,2400,1530),how='grab',prior=shape([T0]),band=13,fade=50,z=Z['throw'],rl=dict(lighten=False,near=5,far=16,dead=.04,**WT))
pickle.dump(dict(OUT),open('o-z.pkl','wb'));print('DONE')
