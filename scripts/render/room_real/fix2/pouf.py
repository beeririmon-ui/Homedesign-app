from base import *
PC='pouf-cj-moroccan-oiled-leather-cognac-45';PR='pouf-cj-rattan-vine-low-stool-a';PK='pouf-cj-cotton-knit-ball-cover'
def pin():
  L={k:q.copy() for k,q in layers('mb0','pouf','cognac').items()};o=L['object'];a=o[...,3]/255;v3=fr(A+'mb0--v3.png');b=cv2.morphologyEx(np.uint8(a>.6),cv2.MORPH_CLOSE,EL(15));b=fillh(b)
  th=layers('mb0','throw','green')['object'][...,3]>3;cur=over(comp('mb0',upto=40),L);df=np.abs(cur-v3).max(2)
  h=(b>0)&~th&(cv2.erode(b,EL(3))>0)&(xx<2470)&(yy<1345);h|=(cv2.dilate(np.uint8(df>14),EL(3))>0)&(xx<2380)&(xx>2255)&(yy>1240)&(yy<1430)&~th&(LAB(v3)[...,1]>5.5)
  n,l,s,_=cv2.connectedComponentsWithStats(np.uint8(h));print('pinhole px',h.sum(),n);o[h]=np.dstack([v3,np.full((H,W),255,np.float32)])[h];  lv=LAB(v3);Z=P2([(2276,1290),(2300,1300),(2346,1340),(2352,1379),(2318,1379),(2305,1362),(2288,1340)],.1)>.5   # the strip between blanket, duvet and pouf
  own=Z&(lv[...,1]>.6)&~((lv[...,0]<34)&(lv[...,1]<3));own=cv2.morphologyEx(np.uint8(own),cv2.MORPH_OPEN,EL(3))>0;own=cv2.morphologyEx(np.uint8(own),cv2.MORPH_CLOSE,EL(3))>0
  o[own]=np.dstack([v3,np.full((H,W),255,np.float32)])[own];o[Z&~own]=0
  t=G(Z&~own,1.)[...,None];t=np.where((Z&~own)[...,None],1,t);D=L['dark'][...,:3];L['dark'][...,:3]=D+(np.maximum(D,225)-D)*t
  if 'light' in L: L['light'][...,:3]*=1-t
  ED[('mb0','pouf',PC)]=L;d=np.abs(comp('mb0')-v3).max(2)[1240:1530,2200:];print('pouf default >12:',(d>12).sum())
def st(v,p):
  o=layers(v,'pouf',p)['object'];m=cv2.erode(np.uint8(o[...,3]>250),EL(9))>0;l=LAB(o[...,:3])[m];return l.mean(0).round(1),l.std(0).round(1)
def rat():
  L={k:q.copy() for k,q in layers('mb0','pouf','rattan').items()};o=L['object'];l=LAB(o[...,:3]);t=np.clip((yy-1330)/180,0,1);l[...,0]=l[...,0]*(1.05+.16*t)+2.5+2*t;l[...,1]=l[...,1]*.72;l[...,2]=l[...,2]*.79+1;l[...,0]=np.where(l[...,0]>62,62+(l[...,0]-62)*.6,l[...,0]);o[...,:3]=np.where(o[...,3:]>0,BGR(l),0);ED[('mb0','pouf',PR)]=L
if __name__=='__main__':
  print('before',st('mb0','rattan'),st('mb1','rattan'));pin();rat();print('after',st('mb0','rattan'))
  a=comp('mb0');r=cv2.imread(C+'ref/pora-0.img');r=cv2.resize(r,(600,600*r.shape[0]//r.shape[1])).astype(np.float32)
  show('e.jpg',a[1150:1530,2150:2700],comp('mb0',{'pouf':'rattan'})[1150:1530,2150:2700],comp('mb1',{'pouf':'rattan'})[1050:1430,1550:2100],r,z=1.3,cols=2)
  show('e2.jpg',a[1230:1400,2240:2540],comp('mb0',{'throw':'muslin'})[1230:1400,2240:2540],fr(A+'mb0--v3.png')[1230:1400,2240:2540],z=2,cols=1)
