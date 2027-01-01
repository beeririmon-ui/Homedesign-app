from go import *
o=cv2.imread(S+'p6.png').astype(np.float32);n=cv2.imread(S+'p2.png').astype(np.float32);GB=lambda i,s:cv2.GaussianBlur(i,(0,0),s);Y,X=np.mgrid[:1530,:2720].astype(np.float32)
def P(q,f=0):
  z=np.zeros((1530,2720),np.uint8);cv2.fillPoly(z,[np.int32(q)],255);z=z.astype(np.float32)/255;return GB(z,f) if f else z
# dark strokes beside the tray
L=cv2.cvtColor(o.clip(0,255).astype(np.uint8),6).astype(np.float32);A0=cv2.cvtColor((o/255).clip(0,1).astype(np.float32),cv2.COLOR_BGR2LAB);bx=P([(774,960),(812,944),(812,972),(794,986),(770,992),(770,972)]);st=((L<cv2.medianBlur(L.astype(np.uint8),21).astype(np.float32)-5)&(bx>0)&~((A0[...,1]>11)&(A0[...,0]<42))).astype(np.uint8);st=cv2.dilate(st*255,np.ones((5,5)))*(bx>0).astype(np.uint8);o=cv2.inpaint(o.clip(0,255).astype(np.uint8),st,5,cv2.INPAINT_NS).astype(np.float32)
# curtain corner at the table
k=P([(500,950),(552,950),(548,980),(530,992),(514,1001),(510,1030),(500,1030)],1.2)*np.clip((Y-950)/34,0,1);src=np.roll(o,56,0);A_=o[930:944,505:545].mean((0,1));B_=src[985:1000,505:530].mean((0,1));src=src*np.clip(A_/B_,.8,1.2);o=o*(1-k[...,None])+src*k[...,None]
# no orange rim round the window jar
J=np.load(S+'jm.npy').astype(np.float32);ring=GB(cv2.dilate(J,np.ones((15,15)))-cv2.erode(J,np.ones((7,7))),1)[...,None];A=cv2.cvtColor((o/255).clip(0,1).astype(np.float32),cv2.COLOR_BGR2LAB);B=A.copy();B[...,1]=np.minimum(B[...,1],8);B[...,2]=np.minimum(B[...,2],17);A=A*(1-ring)+B*ring;o=cv2.cvtColor(A,cv2.COLOR_LAB2BGR)*255
o=o.clip(0,255).round().astype(np.uint8);cv2.imwrite(S+'p7.png',o);im=lambda q,s:cv2.resize(o[q[1]:q[3],q[0]:q[2]],s,interpolation=3)
cv2.imwrite(S+'v.png',np.hstack([im([460,840,860,1060],(1200,660)),im([90,680,330,940],(609,660))]))
