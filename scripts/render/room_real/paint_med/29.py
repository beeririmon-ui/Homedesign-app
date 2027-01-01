from go import *
back(S+'s11.png',[0,0,2720,1530],S+'union-1.png',S+'u.png',None,f=2,gainon=False)
# tone of the union back to the room: only low frequency
a,b=[cv2.imread(S+x).astype(np.float32) for x in('s11.png','u.png')]
print('mean',a.reshape(-1,3).mean(0),b.reshape(-1,3).mean(0),'absdiff',np.abs(a-b).mean())
d=np.abs(cv2.GaussianBlur(a,(0,0),6)-cv2.GaussianBlur(b,(0,0),6)).mean(2);cv2.imwrite(S+'d.png',cv2.resize(np.clip(d*6,0,255).astype(np.uint8),None,fx=.4,fy=.4))
rs=[(300,1000,420,240),(1300,920,420,240),(1950,80,420,240),(1900,1180,420,240),(880,420,420,240),(1700,740,420,240)]
cv2.imwrite(S+'v.png',np.vstack([np.hstack([cv2.resize(i[y:y+h,x:x+w],None,fx=2,fy=2,interpolation=3) for i in(a,b)]) for x,y,w,h in rs]))
