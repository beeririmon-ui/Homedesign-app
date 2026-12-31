from blkgen import *
import rw
def reg():
  E=fr(S+'mixed.png');res=cv2.imread(S+'blanket-1.png');out={}
  for i,b in enumerate(CE):
    o=atlas.back(res,E.clip(0,255).astype(np.uint8),i,b,2,2,SZ).astype(np.float32);e=rw.fit(E,o,b,m=0,thr=34,tone=False,verbose=str(i));c=E.copy();c[b[1]:b[3],b[0]:b[2]]=e;out[i]=c
  return E,out
if __name__=='__main__':
  E,o=reg()
  show('t1.jpg',E,o[0],box=(380,1010,800,1470),z=2.2);show('t2.jpg',E,o[1],o[3],box=(2060,1120,2400,1440),z=2);show('t3.jpg',LAB(o[0])[...,2:]*[[[5]]]*np.ones(3),LAB(o[1])[...,2:]*5*np.ones(3),z=.8,box=(380,1000,1220,1472))
  l=LAB(o[1]);show('t4.jpg',l[...,2:]*6*np.ones(3),l[...,1:2]*8*np.ones(3),box=(1800,1000,2440,1472),z=1)
