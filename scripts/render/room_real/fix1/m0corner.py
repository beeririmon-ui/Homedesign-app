from m0col import *
def quadput(img,src,sq,dq,shade=1.):
  sq=np.float32(sq);dq=np.float32(dq);M=cv2.getPerspectiveTransform(sq,dq);z=math.sqrt(cv2.contourArea(dq)/cv2.contourArea(sq));s=cv2.GaussianBlur(src.astype(np.float32),(0,0),max(.1,.4/z))
  q=cv2.warpPerspective(s,M,(W,H),flags=cv2.INTER_LINEAR);m=np.zeros((H,W),np.uint8);cv2.fillPoly(m,[np.int32(dq*16)],255,cv2.LINE_AA,4);m=m.astype(np.float32)[...,None]/255
  return img*(1-m)+np.clip(q*np.float32(shade),0,255)*m
def turn():
  z=.28;q=[inv('mb1',*p,'z',z)[:2] for p in((1602,1155),(2048,1150),(1820,1250),(1828,1072))];c=np.mean(q,0);u=q[1]-q[0];print('MB1 pouf centre',np.round(c,2),'sides cm',[round(100*float(np.linalg.norm(q[i]-q[j]))) for i,j in((0,2),(2,1),(1,3),(3,0))]);return math.atan2(u[1],u[0]),c
def pouf(A,cam,cen,an,h=.29,tone=(.62,.68,.72)):
  cc=np.array(cen);d=.45*math.sqrt(2)/2;pt=lambda k:cc+d*np.array([math.cos(an+k),math.sin(an+k)]);p=lambda q,z:P(cam,(q[0],q[1],z));cs=[pt(k) for k in(0,math.pi/2,math.pi,-math.pi/2)];o=np.float32(C[cam][0][:2]);i=int(np.argmin([np.linalg.norm(q-o) for q in cs]));Fr,B=cs[i],cs[(i+2)%4];L,Rr=sorted([cs[(i+1)%4],cs[(i+3)%4]],key=lambda q:p(q,0)[0]);v=cv2.imread(S+'ref/pouf-1.img');K=v.shape[1]/960;s=lambda *a:[(x*K,y*K) for x,y in a]
  t=np.float32(tone)
  A=quadput(A,v,s((62,322),(464,500),(470,872),(66,655)),[p(L,h),p(Fr,h),p(Fr,0),p(L,0)],t*1.05)
  A=quadput(A,v,s((464,500),(902,325),(897,655),(470,872)),[p(Fr,h),p(Rr,h),p(Rr,0),p(Fr,0)],t*.72)
  A=quadput(A,v,s((62,322),(484,168),(902,325),(464,500)),[p(L,h),p(B,h),p(Rr,h),p(Fr,h)],t*1.0)
  return A,[p(q,0) for q in(L,Fr,Rr,B)]
def corner(A):
  A=A.astype(np.float32);src=A.copy();cx=int(P('mb0',(1.70,Y,0))[0]);fx=lambda x:np.interp(x,[cx,2720],[1268,1268+(2720-cx)*.476])
  yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
  # back wall on to X 1.70: row tone from the clean strip right of the lamp, texture from the wall by the arch
  st=cv2.GaussianBlur(src[:,2478:2522],(0,0),12).mean(1);st[1035:]=st[1035];tx=src[20:480,1940:2200].copy();tx=tx/cv2.GaussianBlur(tx,(0,0),25);tx=np.vstack([tx,tx[::-1],tx,tx[::-1]])[:H];tx=np.hstack([tx,tx[:,::-1]])[:,:cx-2366]
  fill=st[:,None]*tx;m=np.zeros((H,W),np.float32);m[:1290,2522:cx]=1;m[1020:1290,2366:cx]=1;sh=np.clip((yy-1000)/200,0,1)*np.clip((2560-xx)/200,0,1)*.30
  full=A.copy();full[:,2366:cx]=fill*(1-sh[:,2366:cx,None]);mm=cv2.GaussianBlur(m,(0,0),5);mm[:,cx:]=0;mm[:,cx-12:cx]=1;A=A*(1-mm[...,None])+full*mm[...,None]
  sw=cv2.resize(src[:1030,2560:2720],(2720-cx,1330));A[:1330,cx:]=sw
  fl=(yy>=np.where(xx<cx,1268,fx(xx)))&(xx>2225)
  bed=np.zeros((H,W),np.uint8);cv2.fillPoly(bed,[np.int32([(2100,1000),(2100,1095),(2160,1142),(2225,1222),(2298,1322),(2335,1350),(2372,1402),(2402,1460),(2430,1530),(2100,1530)])],255)
  lamp=np.zeros((H,W),np.uint8);cv2.ellipse(lamp,(2327,1290),(62,30),0,0,360,255,-1);src[1240:1330,2327:2395]=src[1240:1330,2259:2327][:,::-1]
  ang=(xx-1360)/np.maximum(yy-704,1);k=np.sin(ang*24)*.06+np.sin(ang*61)*.05;col=np.float32([44,53,68])*(1+k[...,None])*(.8+.35*(yy-1260)/270)[...,None];col[np.abs((ang/.16)%1-.5)<.025]*=.5
  f=cv2.GaussianBlur((fl&(lamp==0)).astype(np.float32),(0,0),1)[...,None];A=A*(1-f)+col*f
  lm=cv2.GaussianBlur(lamp,(0,0),1.2).astype(np.float32)[...,None]/255;lm[:1000]=0;A=A*(1-lm)+src*lm
  bb=b[1125:1425,2360:2660];q=np.zeros((300,300),np.uint8);cv2.fillPoly(q,[np.int32([(155,42),(200,52),(235,70),(250,92),(257,140),(270,162),(261,190),(257,230),(240,262),(205,283),(155,289)])],255);cv2.polylines(q,[np.int32([(208,62),(212,40),(235,11),(256,5),(265,15),(262,40),(250,72)])],False,255,9)
  c=bb[:,155:][:,::-1];q=q[:,155:][:,::-1].astype(np.float32)/255;ex=np.where(q.max(0)>0)[0][0];s=.19*F/(21.05-18.17)/(q.shape[1]-ex);bx=P('mb0',(1.53,18.17,0))[0];by=P('mb0',(1.53,18.17+.12,0))[1];print('basket left edge',bx-s*(q.shape[1]-ex),'bottom',by)
  A=put(A,c,q,np.float32([[s,0,bx-s*q.shape[1]],[0,s,by-s*289],[0,0,1]]),np.float32([.95,.95,.95]))
  an,cc=turn();A,pb=pouf(A,'mb0',(.70,18.68),an);print('pouf mb0 base',np.int32(pb).tolist())
  bm=cv2.GaussianBlur(bed,(0,0),1.2).astype(np.float32)[...,None]/255;return A*(1-bm)+a*bm
if __name__=='__main__':
  A=corner(a);cv2.imwrite(S+'k.jpg',A[700:1530,1900:2720].astype(np.uint8))
