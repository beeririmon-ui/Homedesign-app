from base import *
AV='cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master-avocado-green-1pcs'
def run(v):
  L=layers(v,'cushions','avocado');L={k:q.copy() for k,q in L.items()};o=L['object'];a=o[...,3]/255;c=o[...,:3];l=LAB(c);v3=fr(A+v+'--v3.png')
  ok=(a>.5)&~((l[...,0]>50)&(l[...,2]<17)&(yy>(900 if v=='mb0' else 838)))   # duvet bits
  if v=='mb1': ok&=~((yy>836)&(xx<1275+(yy-836)*.3))
  m=biggest(cv2.morphologyEx(np.uint8(ok),cv2.MORPH_OPEN,EL(9)));lv=LAB(v3)
  dn=np.uint8([[1]]*7+[[0]]*6)[::-1];lb=LAB(comp(v,off=('cushions',)));low=(cv2.dilate(m,np.ones((19,1),np.uint8))>0)&(m==0)&((lv[...,0]<46)&(lv[...,1]<13)|(lb[...,0]<55)|(lb[...,1]>11))&(yy>(898 if v=='mb0' else 838))&(yy<(921 if v=='mb0' else 856))&((xx<1525) if v=='mb0' else (xx<1462)&(xx>1276));low=np.float32(low);m=np.maximum(m,np.uint8(low));m=cv2.morphologyEx(m,cv2.MORPH_OPEN,EL(7));m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,EL(5))
  m=np.uint8(G(biggest(m),1.3)>.52);al=np.clip(G(m,.7),0,1);al[al<.02]=0
  gr=(l[...,1]<(5 if v=='mb1' else 6))&(l[...,2]>(6 if v=='mb1' else np.where((xx<1235)|(np.abs(xx-1358)<9)&(yy<814),24,8)))&(a>.9);inn=np.uint8(((cv2.erode(m,EL(5))>0)&gr)|(cv2.erode(m,EL(15))>0));inn=np.uint8((cv2.morphologyEx(inn,cv2.MORPH_OPEN,EL(3))>0));col=grow(c,inn,14);tex=np.clip(lum(c)/np.maximum(lum(col),1),.72 if v=='mb1' else .93,1.12)[...,None]*np.float32(a>.9)[...,None]+np.float32(a<=.9)[...,None];col=np.where(((l[...,1]>5)&(l[...,0]<30))[...,None],col*(.8 if v=='mb1' else .9),col*tex);col=np.where(cv2.erode(m,EL(17))[...,None]>0,c,col);md=np.float32(cv2.medianBlur(col.clip(0,255).astype(np.uint8),5));col=np.where(((lum(col)<lum(md)*.86)&(m>0)&(cv2.erode(m,EL(21))==0)&(np.abs(xx-(1339 if v=='mb1' else 1350))>8))[...,None],md,col);
  no=np.dstack([np.where((inn>0)[...,None],c,col),al*255]);no[al==0]=0
  base=comp(v,upto=36);D=L['dark'].copy() if 'dark' in L else np.full((H,W,3),255.,np.float32)
  D[...,:3]=cv2.GaussianBlur(D[...,:3],(0,0),.01) if 0 else D[...,:3]
  # thin contact shade that v3 had right beside the cushion: into the dark map, neutral
  cur=base*(D[...,:3]/255)*(1-al[...,None])+no[...,:3]*al[...,None];r=np.clip((lum(v3)+3)/(lum(cur)+3),.4,1);ring=(cv2.dilate(m,EL(11))>0)&(m==0)&(yy>(800 if v=='mb0' else 735));r=np.where(ring,r,1).astype(np.float32);r=1-(1-r)*np.clip(1-cv2.distanceTransform(1-m,cv2.DIST_L2,5)/5,0,1);r=G(cv2.erode(r,np.ones((2,2))),1.1)
  t=np.clip(cv2.dilate(m,EL(3))*0+1,0,1);D[...,:3]=D[...,:3]*r[...,None]
  ED[(v,'cushions',AV)]=dict(object=no,dark=D);return m
def wedge():   # MB0: what shows between two light pillows is the shaded headboard, not the old red pillow
  for p in('khaki','coconut'):
    L={k:q.copy() for k,q in layers('mb0','pillowcases',p).items()};c=comp('mb0',{'pillowcases':p},upto=36);l=LAB(c);k=np.uint8((l[...,1]>6)&(l[...,0]<24)&(P2([(1360,763),(1382,763),(1389,812),(1354,812)],.5)>.5));k=cv2.dilate(cv2.morphologyEx(k,cv2.MORPH_CLOSE,EL(5)),EL(3));a=G(k,.8)
    w=l.copy();w[...,0]=np.clip(14+.25*(l[...,0]-12)+7*np.clip((800-yy)/60,0,1)+1.2*np.sin(yy/5+xx/60),8,30);w[...,1]=7.5;w[...,2]=9;w=BGR(w)
    o=L['object'];A=o[...,3]/255;n=1-(1-A)*(1-a);o[...,:3]=np.where(n[...,None]>0,(o[...,:3]*(A*(1-a))[...,None]+w*a[...,None])/np.maximum(n,1e-3)[...,None],0);o[...,3]=n*255;ED[('mb0','pillowcases',row('mb0','pillowcases',p)['product'])]=L
if __name__=='__main__':
  for v,b in(('mb0',(1195,770,1545,935)),('mb1',(1235,690,1500,870))):
    if v=='mb0': wedge()
    old=comp(v),comp(v,{'pillowcases':'khaki'});run(v);new=comp(v),comp(v,{'pillowcases':'khaki'}),comp(v,{'pillowcases':'coconut'});v3=fr(A+v+'--v3.png');show(f'c-{v}.jpg',v3,new[0],old[1],new[1],new[2],np.abs(new[0]-v3)*4,box=b,z=2.6,cols=2)
    x=np.abs(new[0]-v3).max(2)[b[1]:b[3],b[0]:b[2]];print(v,x.max(),(x>20).sum())
