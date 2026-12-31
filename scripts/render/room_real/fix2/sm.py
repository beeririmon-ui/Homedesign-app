from thr import *
def waf():
  v='mb1';p=row(v,'bench-throw','waffle')['product'];L={k:q.copy() for k,q in layers(v,'bench-throw',p).items()};o=L['object'];l=LAB(o[...,:3]);l[...,0]=np.clip(l[...,0]*1.05+3,0,96);l[...,1]=l[...,1]*.52+1.2;l[...,2]=l[...,2]*.74+1;o[...,:3]=np.where(o[...,3:]>0,BGR(l),0);ED[(v,'bench-throw',p)]=L
def tray():
  v='mb0';p=row(v,'nightstand-tray','low-rim')['product'];L={k:q.copy() for k,q in layers(v,'nightstand-tray',p).items()};o=L['object'];cx=701.5
  M=np.float32([[-1,0,2*cx],[0,1,0]]);m=cv2.warpAffine(o,M,(W,H));t=np.clip((xx-(cx-4))/8,0,1)[...,None];sh=1-.13*np.clip((xx-cx)/70,0,1)
  a=np.maximum(np.where(xx<cx,o[...,3],0),np.where(xx>=cx,m[...,3],0));c=o[...,:3]*(1-t)+m[...,:3]*t*sh[...,None]
  d=((xx-748)/31)**2+((yy-988.5)/6.5)**2;c=c*(1-.55*np.clip(1.25-d,0,1)**1.3*np.float32(yy<998))[...,None];L['object']=np.dstack([np.where(a[...,None]>0,c,0),a]);ED[(v,'nightstand-tray',p)]=L
def curt():
  v='mb1';p=row(v,'curtains','tassel')['product'];L={k:q.copy() for k,q in layers(v,'curtains',p).items()};o=L['object'];ex=[560,600,662,712,750,787,806];ey=[925,919,911.5,910.5,902,892,888];e=np.interp(xx[0],ex,ey)
  fs=np.interp(xx[0],[560,700,806],[930-14,900-16,868-16]);dy=yy-fs[None];src=np.where(dy>0,fs[None]-dy,yy).astype(np.float32);cl=cv2.remap(o[...,:3],xx,src,1);cl=cl*(1-.10*np.clip(dy/40,0,1))[...,None]
  z=np.clip((xx-572)/6,0,1)*np.clip((783.5-xx)/3,0,1)*np.clip(dy/6,0,1);al=np.clip(e[None]+1.5-yy,0,1)*z;A0=o[...,3]/255;n=np.maximum(A0*np.where((z>0)&(yy>e[None]+1),0,1),al);zc=np.where(A0<.6,1,z)[...,None];o[...,:3]=np.where((z>0)[...,None],o[...,:3]*(1-zc)+cl*zc,o[...,:3]);o[...,3]=n*255;o[n==0]=0;ED[(v,'curtains',p)]=L
if __name__=='__main__':
  tray();curt();g=lambda **k:comp('mb1',{q.replace('_','-'):w for q,w in k.items()})
  D=[q['product'] for q in MAN['frames']['mb0']['slots']['trinket-dish']['options']]
  show('l2.jpg',*[comp('mb0',{'nightstand-tray':'low-rim','trinket-dish':d}) for d in D],comp('mb0',{'nightstand-tray':'low-rim'},off=('trinket-dish',)),box=(590,920,830,1020),z=3.6,cols=2)
  show('l3.jpg',g(curtains='tassel'),g(curtains='tassel',bedding='washed'),g(curtains='tassel',bedding='gauze',throw='linen'),box=(500,700,960,960),z=2,cols=1)
