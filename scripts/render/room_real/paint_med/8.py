from go import *
c=PLAN['MB1-wall-L']['crop']
back(S+'s4.png',c,S+'wall-L-1.png',S+'s4b.png',[[(1245,480),(1400,480),(1412,530),(1412,632),(1245,632)]],f=16)
z=np.load(S+'vase.npz');ct,al=z['ct'],z['al'].copy();H_,W_=al.shape
ys=np.arange(int(H_*.55),H_);R_=np.array([np.where(al[y]>0)[0][-1] for y in ys]);ok=ys<H_*.88;k=np.polyfit(ys[ok],R_[ok],2);L_=np.array([np.where(al[y]>0)[0][0] for y in ys]);print(R_[::20],np.polyval(k,ys)[::20].round(),L_[::20])
for y in ys[ys>H_*.84]: al[y,int(np.polyval(k,y)-max(0,(y-H_*.975))*2.0):]=0
bx=[1262,494,1340,618];x0,y0,x1,y1=bx;s=cv2.imread(S+'s4b.png');hh=y1-y0;ww=round(hh*W_/H_)+1;v=cv2.resize(ct,(ww,hh),interpolation=cv2.INTER_AREA);a=cv2.resize(al,(ww,hh),interpolation=cv2.INTER_AREA)[...,None];X=(x0+x1-ww)//2;q=np.s_[y0:y1,X:X+ww];s[q]=s[q]*(1-a)+v*a;cv2.imwrite(S+'s4c.png',s)
bd=np.full((620,620,3),205,np.uint8);k=540/H_;v=cv2.resize(ct,None,fx=k,fy=k,interpolation=cv2.INTER_AREA);a=cv2.resize(al,(v.shape[1],v.shape[0]))[...,None];x=(620-v.shape[1])//2;q=np.s_[40:40+v.shape[0],x:x+v.shape[1]];bd[q]=bd[q]*(1-a)+v*a
cv2.imwrite(S+'MB1-wall-R3-board.jpg',np.hstack([bd,cv2.imread(S+'MB1-wall-R-board.jpg')]),[1,93])
o=crop(S+'s4c.png',[1225,230,2205,781]);cv2.imwrite(S+'v.png',np.vstack([cv2.resize(o,(1860,1046)),cv2.imread(S+'MB1-wall-R3-board.jpg')]))
