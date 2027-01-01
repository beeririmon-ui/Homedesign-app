from go import *
i=cv2.imread(C71+'ref/shelf-vase-left-cj-rustic-pottery-20x31/sku-CJJT239698502BY.jpg');h,w=i.shape[:2];print(h,w)
m=np.full((h,w),0,np.uint8)
q=lambda P:np.int32(np.float32(P)*[w,h])
out=[(0.36,0.27),(0.65,0.26),(0.66,0.31),(0.72,0.36),(0.74,0.45),(0.72,0.7),(0.68,0.90),(0.655,0.945),(0.40,0.95),(0.385,0.9),(0.32,0.7),(0.285,0.5),(0.29,0.38),(0.33,0.33)]
ins=[(0.42,0.33),(0.60,0.33),(0.67,0.42),(0.66,0.6),(0.62,0.86),(0.45,0.88),(0.37,0.7),(0.335,0.5),(0.35,0.4)]
cv2.fillPoly(m,[q(out)],3);cv2.fillPoly(m,[q(ins)],1)
cv2.grabCut(i,m,None,np.zeros((1,65)),np.zeros((1,65)),8,cv2.GC_INIT_WITH_MASK)
a=((m==1)|(m==3)).astype(np.uint8);a=cv2.morphologyEx(cv2.morphologyEx(a,cv2.MORPH_OPEN,np.ones((9,9))),cv2.MORPH_CLOSE,np.ones((15,15)))
n,l,s,_=cv2.connectedComponentsWithStats(a);a=(l==1+np.argmax(s[1:,4])).astype(np.uint8);a=(cv2.GaussianBlur(a.astype(np.float32),(0,0),6)>.5).astype(np.float32)
x,y,ww,hh=cv2.boundingRect(a.astype(np.uint8));print(x,y,ww,hh,ww/hh)
ct=i[y:y+hh,x:x+ww];al=a[y:y+hh,x:x+ww];np.savez(S+'vase.npz',ct=ct,al=al)
g=np.full((hh+60,ww+60,3),205,np.uint8);g[30:-30,30:-30]=g[30:-30,30:-30]*(1-al[...,None])+ct*al[...,None];cv2.imwrite(S+'v.png',cv2.resize(g,None,fx=.6,fy=.6))
