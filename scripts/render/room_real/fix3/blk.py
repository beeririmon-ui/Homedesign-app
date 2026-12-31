"""linen blanket MB0: redrawn cloth left (x<1220) and right (x>1700) with its own fringe matte; the middle stays"""
from blk1 import *
from blkgen import mixed
def nm(x,m,s): m=np.float32(m);return np.dstack([G(x[...,i]*m,s) for i in range(3)])/(G(m,s)[...,None]+1e-5)
def fill(x,m): # local colour of the pixels in m, also far from them
  o=None
  for s in(40,16,7):
    w=np.clip(G(np.float32(m),s)*12,0,1)[...,None];q=nm(x,m,s);o=q if o is None else o*(1-w)+q*w
  return o
def linen():
  E,o=reg();L={k:q.copy() for k,q in layers('mb0','throw','linen').items()};ob=L['object'];a0=ob[...,3]/255;a0[(xx<424)&(yy<1322)&(yy>1290)]=0;s=biggest(a0>.5);s=fillh(s);a0=a0*(cv2.dilate(s,EL(3))>0)
  wl=np.clip((1215-xx)/90,0,1);wr_=np.clip((xx-1705)/90,0,1)
  core=cv2.erode(s,EL(25))>0;col=ob[...,:3].copy();al=a0.copy()
  for c,w,b in((o[0],wl,CE[0]),(o[1],wr_,CE[1])):
    t=nm(E,core&(w>0),45)-nm(c,core&(w>0),45);t[~np.isfinite(t)]=0;far=(G(np.float32(core&(w>0)),45)<.02)[...,None];t=np.where(far,0,t);m=np.where((core&(w>0))[...,None],0,0);mt=np.median(t[core&(w>.5)],0);t=np.where(far,mt,t);c=np.clip(c+t*.8,0,255);print('tone',mt.round(1))
    l=LAB(c)*np.float32([.6,1,1.3]);inn=(cv2.erode(s,EL(19))>0)&(w>0);bg=(cv2.dilate(s,EL(29))==0)&(cv2.dilate(s,EL(91))>0);F_=fill(l,inn);B_=fill(l,bg);d=F_-B_;p=((l-B_)*d).sum(2)/np.maximum((d*d).sum(2),30)
    fr_=(yy>1150)&((xx<1220)&((xx<560)|(yy>1240))|(xx>1690)&((yy>1150)|(xx<2000))) ;p=np.clip((p-.42)/.36,0,1);p=np.maximum(p*(cv2.dilate(s,EL(25))>0),cv2.erode(s,EL(17)))
    # shoulders in front of furniture and wall: the smooth outline, no colour guess
    sh=np.zeros((H,W),bool);sh|=(xx<900)&(yy<1296-(np.clip(xx-420,0,480))*.33);sh|=(xx>1890)&(yy<1262+np.clip(xx-2262,-400,0)*.02)&(yy<1180+(xx-1890)*.27)
    sm=np.clip(G(np.float32(cv2.morphologyEx(cv2.morphologyEx(s,cv2.MORPH_OPEN,EL(9)),cv2.MORPH_CLOSE,EL(9))),2.2)*2.2-.72,0,1);W_=G(np.float32(sh),1.5);p=p*(1-W_)+sm*W_
    k=biggest(p>.4);p=p*(cv2.dilate(k,EL(5))>0);p=np.maximum(p,np.float32(fillh(k))*(cv2.erode(s,EL(13))>0));p[p<.05]=0;p[b[3]-2:]*=0
    ok=(p>.96)&(cv2.erode(np.uint8(p>.9),EL(3))>0);ok&=~((LAB(c)[...,0]<26));q=grow(c,ok,9);kk=np.float32(p>.985)*np.float32(ok);kk=G(kk,.6)[...,None];q=c*kk+q*(1-kk)
    col=col*(1-w[...,None])+q*w[...,None];al=al*(1-w)+p*w
  # colours under a transparent edge at the hand-over
  al[al<.03]=0;n=np.dstack([col.clip(0,255),al*255]);n[al==0]=0;L['object']=n.round();ED[('mb0','throw',row('mb0','throw','linen')['product'])]=L;return L
if __name__=='__main__':
  linen();T=lambda **k:comp('mb0',{'throw':'linen',**k});P=[T(),T(bedding='washed'),T(bedding='gauze')]
  show('v1.jpg',P[0],P[1],box=(380,1010,860,1470),z=2);show('v2.jpg',P[0],P[1],T(bedding='washed',pouf='knit'),box=(2040,1100,2400,1450),z=2);show('v3.jpg',P[0],P[1],box=(380,1000,2400,1480),z=.95,cols=1);wr('P1.png',P[1])
