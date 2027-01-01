from go import *
c=[190,50,1060,920]
# curtain only from the window call; the jar goes back to the pasted one
back(S+'s5.png',c,S+'window-1.png',S+'s6.png',[[(742,92),(900,125),(905,840),(858,850),(852,905),(737,900),(737,640)]],f=8)
s=cv2.imread(S+'s6.png').astype(np.float32);old=s.copy()
# curtain runs on behind the bed: the part above its hem made longer
src=old[640:838,725:875];t=cv2.resize(src,(150,275),interpolation=cv2.INTER_CUBIC);lay=old.copy();lay[640:915,725:875]=t
m=np.zeros(s.shape[:2],np.uint8);cv2.fillPoly(m,[np.int32([(759,700),(872,700),(870,842),(856,850),(855,889),(810,896),(757,902)])],255);ramp=np.clip((np.arange(1530)-700)/60.,0,1)[:,None]
a=(cv2.GaussianBlur(m,(0,0),1).astype(np.float32)/255*ramp)[...,None];s=s*(1-a)+lay*a
# jar at 0.93 on its own foot, dust specks out
e=cv2.imread(C71+'empty/MB1.png').astype(np.float32);b0=cv2.imread(S+'s0.png');j=np.s_[640:770,612:722]
jar=b0[j].copy();top=cv2.morphologyEx(cv2.cvtColor(jar,6),cv2.MORPH_TOPHAT,np.ones((7,7)));inner=np.zeros(jar.shape[:2],np.uint8);cv2.ellipse(inner,(55,70),(34,45),0,0,360,1,-1);sp=cv2.dilate(((top>18)&(inner>0)).astype(np.uint8),np.ones((3,3)));jar=cv2.inpaint(jar,sp,3,cv2.INPAINT_TELEA)
d=(np.abs(b0[j].astype(int)-e[j]).max(2)>9).astype(np.uint8);d=cv2.morphologyEx(d,cv2.MORPH_OPEN,np.ones((3,3)));cs,_=cv2.findContours(d,cv2.RETR_EXTERNAL,2);q=max(cs,key=cv2.contourArea);print('jar',cv2.boundingRect(q));d=np.zeros_like(d);cv2.drawContours(d,[q],-1,1,-1)
x,y,w,h=cv2.boundingRect(q);M=cv2.getRotationMatrix2D((x+w/2,y+h),0,.93);J=cv2.warpAffine(jar,M,(110,130),borderMode=cv2.BORDER_REPLICATE).astype(np.float32);A=cv2.warpAffine(cv2.GaussianBlur(d.astype(np.float32),(0,0),.7),M,(110,130))[...,None]
s[j]=s[j]*0+0+ (lambda bg:bg*(1-A)+J*A)(cv2.imread(S+'s6.png').astype(np.float32)[j]*0+e[j])
cv2.imwrite(S+'s6b.png',s.clip(0,255).astype(np.uint8))
c=[560,590,1240,972];cv2.imwrite(S+'v.png',cv2.resize(crop(S+'s6b.png',c),None,fx=2.4,fy=2.4,interpolation=3))
b1=cv2.imread(S+'MB1-window-board.jpg')[:,620:];cv2.imwrite(S+'left4-board.jpg',np.hstack([cv2.imread(S+'MB1-left-table-board.jpg'),b1]),[1,93])
