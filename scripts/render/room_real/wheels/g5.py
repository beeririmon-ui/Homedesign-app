from g4 import *
import g4,rw
def seg(im,box,thr=(.3,.7)):
  x,y,X,Y=box;p=isnets([im[y:Y,x:X]])[0];a=np.zeros((H,W),np.float32);a[y:Y,x:X]=np.clip((p-thr[0])/(thr[1]-thr[0]),0,1);return a
def dmask(r,base,b,thr=20,op=5):
  x,y,X,Y=b;d=np.uint8(G(np.abs(r-base).max(2),1)>thr);k=np.zeros((H,W),np.uint8);k[y:Y,x:X]=d[y:Y,x:X];k=cv2.morphologyEx(k,cv2.MORPH_OPEN,np.ones((op,op)));n,l,s,_=cv2.connectedComponentsWithStats(k);k=np.uint8(l==1+s[1:,4].argmax())
  c,_=cv2.findContours(k,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);k[:]=0;cv2.drawContours(k,c,-1,1,-1);return cv2.morphologyEx(k,cv2.MORPH_OPEN,cv2.getStructuringElement(2,(9,9)))
def jute(v):
  base=state(v,['cushion']);r=cellof('jut-1.png',0 if v=='mb0' else 1,v,'J',base);b=(1210,610,1560,960) if v=='mb0' else (1240,630,1510,880);q=cv2.cvtColor(np.float32(r)/255,cv2.COLOR_BGR2LAB);t=np.where((q[...,1]<13)[...,None],r,base);a=dmask(t,base,b);a=G(cv2.erode(a,np.ones((3,3))),1.)
  # flatten the blotchy light, then lay the light of the default cushion's place on it
  l=cv2.cvtColor(np.float32(r)/255,cv2.COLOR_BGR2LAB);k=a+1e-4;lo=G(l[...,0]*a,16)/G(k,16);mean=(l[...,0]*a).sum()/a.sum();l[...,0]=np.clip(l[...,0]-(lo-mean)*.85,0,100);r=cv2.cvtColor(l,cv2.COLOR_LAB2BGR)*255
  if v=='mb0': cx,cy,M=1385,800,cv2.getRotationMatrix2D((1385,800),5,.93);M[1,2]+=42;P1=[(1200,640),(1330,640),(1580,860),(1580,1000),(1470,1000),(1180,770)];P2=[(1150,840),(1290,840),(1390,960),(1150,960)]
  else: M=cv2.getRotationMatrix2D((1370,760),5,.93);M[1,2]+=26;P1=[(1240,650),(1330,650),(1520,800),(1520,880),(1430,880),(1220,730)];P2=[(1220,790),(1300,780),(1380,870),(1220,870)]
  r=cv2.warpAffine(r,M,(W,H),flags=1,borderMode=1);a=cv2.warpAffine(a,M,(W,H),flags=1)
  sun=np.clip(feather(P1,6)+feather(P2,6),0,1);r=r*(np.float32([.55,.56,.6])*(1-sun)+np.float32([.86,.97,1.08])*sun)
  q=cv2.cvtColor(np.float32(base)/255,cv2.COLOR_BGR2LAB);d=np.float32((q[...,1]<17)&(q[...,0]>42));y0=880 if v=='mb0' else 815;d[:y0]=0;d=G(cv2.morphologyEx(cv2.morphologyEx(d,cv2.MORPH_OPEN,np.ones((9,9))),cv2.MORPH_CLOSE,np.ones((25,25))),1.2);a=a*(1-d)
  sh=np.roll(G(a,9),(4,8),(0,1))*.35*(1-d);return (base*(1-sh[...,None]))*(1-a[...,None])+r*a[...,None]
def plate2():
  v='mb1';base=state(v,['plate']);b=CROP[v]['PL'];r=cellof('sm-1.png',0,v,'PL',base);a=seg(r,(1270,310,1520,560));ys,xs=np.where(a>.5);x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1;print('plate',x0,x1,y0,y1)
  q=[PR(v,(-.7+sx*.19,Y0_,ZC_+sz*.19)) for sx,sz in((-1,1),(1,1),(1,-1),(-1,-1))];M=cv2.getPerspectiveTransform(np.float32([[x0,y0],[x1,y0],[x1,y1],[x0,y1]]),np.float32(q));g=cv2.warpPerspective(r,M,(W,H),flags=1);A2=cv2.warpPerspective(a,M,(W,H))
  sh=np.roll(G(A2,4),(5,8),(0,1))*.4;im=base*(1-sh[...,None]);f=G(fr(A+'mb1--v3.png')[...,1],8);p,z=np.percentile(f[330:530,1310:1490],[10,90]);g=g*(.62+.45*np.clip((f-p)/(z-p),0,1))[...,None];g=g*np.float32([.95,.93,1.05]);return im*(1-A2[...,None])+g*A2[...,None]
PR,Y0_,ZC_=col.PR,col.Y0,col.ZC
CROP['mb1'].update(Wm=(60,0,1020,540))
D=dict(r3=dict(cells=lambda:[(jute('mb0'),'mb0','J'),(jute('mb1'),'mb1','J'),(plate2(),'mb1','PL'),(pecan('mb1'),'mb1','Wm')],
 board=D0['jut']['board'][:2]+[('G braided plate, close','wahy-0',None),('G round braided plate','wahy-2',None),('3 bamboo blind, pecan','cude-0',None)],
 p="Things were cut out and roughly pasted in. Make each belong to its photograph, at exactly the same place, outline, angle and size, never larger.\nPhotograph 1 (top left) and photograph 2 (top right): the square cushion B on the bed: cream cotton, ONE caramel-tan jute band in the middle, beside it on each side a wide band of CREAM open-work weave with faint diamonds and a row of small eyelets, plain cream edges. It is a soft, heavy cushion that has been leaning there for hours: tilted back on the red pillows, its lower edge sunk behind the soft fold of the duvet, the sides bulging a little, corners soft and unequal, two or three gentle creases, a dent and a soft shadow on the red pillows around it. A diagonal band of sun lies across it and a small patch at its lower left; the rest is in soft warm shade, as painted.\nPhotograph 3 (bottom left): the round braided plate G hangs flat on the wall and is seen at an angle, so it is a narrow ELLIPSE, higher than wide, exactly as pasted, not a circle; wide flat braids, golden honey brown; the sun and shade of the wall run on across it; thin soft shadow at its right edge.\nPhotograph 4 (bottom right): the pasted bamboo blind 3 in the window becomes real: thin flat horizontal slats in pecan brown with irregular grain and narrow gaps where daylight glows through, thin cords, a slim slatted bottom edge, the window bars behind showing as soft darker bands; the window sash, frame, sky, wall and beam stay exactly as they are, seen from exactly the same angle. "))
g4.D=D
if __name__=='__main__':
  for a in sys.argv[1:]: go(a)
