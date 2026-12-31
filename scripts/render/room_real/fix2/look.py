from chk import *
def sh(n,L,z=1,cols=2):
  T=[cv2.resize(i,None,fx=z,fy=z,interpolation=cv2.INTER_CUBIC if z>1 else 3) for i in L];h=max(i.shape[0] for i in T);w=max(i.shape[1] for i in T);T=[cv2.copyMakeBorder(i,0,h-i.shape[0]+4,0,w-i.shape[1]+4,0,value=(255,)*3) for i in T]
  while len(T)%cols: T.append(np.full_like(T[0],255))
  cv2.imwrite(S+n,np.vstack([np.hstack(T[k:k+cols]) for k in range(0,len(T),cols)]),[1,88])
C1=dict(bedding='washed',pillowcases='khaki',throw='linen',candle_holders='clay',nightstand_tray='low-rim',pouf='rattan',curtains='tassel',trinket_dish='suiyuan')
C2=dict(bedding='gauze',pillowcases='coconut',throw='muslin',candle_holders='clay',pouf='knit',curtains='tassel',trinket_dish='footed')
if __name__=='__main__':
  P=[pic('mb0',**C1),pic('mb1',**C1,planter='tall',bench_throw='waffle'),pic('mb0',**C2),pic('mb1',**C2,planter='tall',bench_throw='muslin')]
  for i,p in enumerate(P): cv2.imwrite(S+f'P{i}.png',p)
  sh('u1.jpg',[*P[:2]],.62,1);sh('u2.jpg',[*P[2:]],.62,1)
