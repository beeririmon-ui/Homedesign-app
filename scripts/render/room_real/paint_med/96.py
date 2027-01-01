import sys;sys.path.insert(0,'/home/user/homedesign-app/scripts/render/room_real/collage')
import med
from go import *
o=cv2.imread(S+'p6.png');a=med.C['MB0'];A=cv2.cvtColor(o.astype(np.float32)/255,cv2.COLOR_BGR2LAB);res={};v=o.copy()
def seg(k,b,bt=None):
  x0,y0,x1,y1=b;p=26;c=o[y0-p:y1+p,max(0,x0-p):x1+p];ox=max(0,x0-p);m=np.full(c.shape[:2],0,np.uint8);m[p-6:p+y1-y0+6,x0-ox-6:x1-ox+6]=3;dx,dy=int((x1-x0)*.3),int((y1-y0)*.12);m[p+dy:p+y1-y0-dy,x0-ox+dx:x1-ox-dx]=1
  cv2.grabCut(c,m,None,np.zeros((1,65)),np.zeros((1,65)),8,cv2.GC_INIT_WITH_MASK);z=((m==1)|(m==3)).astype(np.uint8);z=cv2.morphologyEx(z,cv2.MORPH_OPEN,np.ones((2,2)));n,l,s,_=cv2.connectedComponentsWithStats(z);i=1+s[1:,4].argmax();x,y,w,h=s[i][:4];res[k]=[int(x+ox),int(y+y0-p),int(x+ox+w),int(y+y0-p+h)];q=res[k];cv2.rectangle(v,tuple(q[:2]),tuple(q[2:]),(0,0,255),1)
def col(k,b,f):
  x0,y0,x1,y1=b;z=f(A[y0:y1,x0:x1]).astype(np.uint8);z=cv2.morphologyEx(z,cv2.MORPH_OPEN,np.ones((3,3)));z=cv2.morphologyEx(z,cv2.MORPH_CLOSE,np.ones((9,9)));n,l,s,_=cv2.connectedComponentsWithStats(z);x,y,w,h=s[1+s[1:,4].argmax()][:4];q=res[k]=[int(x+x0),int(y+y0),int(x+x0+w),int(y+y0+h)];cv2.rectangle(v,tuple(q[:2]),tuple(q[2:]),(255,0,255),1)
seg('sill-vase',[136,732,279,914]);seg('shelf-vase-left',[1223,517,1322,676]);seg('shelf-vase-right',[1673,533,1744,677]);seg('nightstand-vase',[618,820,696,977]);seg('pitcher',[1946,849,2027,983]);seg('jar',[2037,899,2109,984])
seg('sconce-left-shade',[661,540,750,612]);seg('sconce-right-shade',[1971,540,2061,612])
col('tray',[585,955,790,1005],lambda p:(p[...,1]>12)&(p[...,0]<45));col('tile',[680,966,765,992],lambda p:(p[...,0]>58))
col('plate-1',[1968,978,2048,1006],lambda p:(p[...,0]<22)&(p[...,1]<4));col('plate-2',[2058,978,2145,1006],lambda p:(p[...,0]<22)&(p[...,1]<4))
col('pillow-left',[930,750,1380,965],lambda p:(p[...,1]>17)&(p[...,2]>24));col('pillow-right',[1380,760,1800,965],lambda p:(p[...,1]>17)&(p[...,2]>24));col('cushion',[1170,830,1500,1000],lambda p:(p[...,1]<-4)&(p[...,2]>14))
col('towel-red',[440,1020,2260,1260],lambda p:(p[...,1]>10));col('holder',[2455,1060,2712,1385],lambda p:(p[...,0]<20)&(p[...,1]<8))
pm=lambda p:a.ppm(p)/100;P={'sill-vase':[-2.42,18.35,.75],'shelf-vase-left':[-.86,17.76,1.1],'shelf-vase-right':[-.07,17.76,1.1],'nightstand-vase':[-1.95,17.84,.56],'pitcher':[.42,17.8,.55],'jar':[.57,17.82,.55],'sconce-left-shade':[-1.875,17.8,1.2],'sconce-right-shade':[.475,17.8,1.2],'tray':[-1.88,17.88,.56],'tile':[-1.79,17.92,.57],'plate-1':[.4,17.98,.55],'plate-2':[.55,17.98,.55],'pillow-left':[-1.13,17.9,.65],'pillow-right':[-.27,17.9,.65],'cushion':[-.7,18.1,.62],'holder':[1.22,18.2,.2]}
for k,q in res.items(): print(k,q,[round((q[2]-q[0])/pm(P[k]),1),round((q[3]-q[1])/pm(P[k]),1)] if k in P else '')
json.dump({k:dict(box=q,cm=[round((q[2]-q[0])/pm(P[k]),1),round((q[3]-q[1])/pm(P[k]),1)] if k in P else None) for k,q in res.items()},open(S+'boxes0.json','w'))
im=lambda q,s:cv2.resize(v[q[1]:q[3],q[0]:q[2]],s,interpolation=3)
cv2.imwrite(S+'v.png',np.vstack([np.hstack([im([100,700,820,1030],(1200,550)),im([1900,820,2260,1030],(943,550))]),np.hstack([im([920,740,1820,1020],(1200,373)),im([1180,480,1800,700],(943,373))]),np.hstack([im([420,1000,2320,1280],(1750,258)),im([2440,1040,2720,1400],(393,258))])]));cv2.imwrite(S+'v2.jpg',o,[1,93])
