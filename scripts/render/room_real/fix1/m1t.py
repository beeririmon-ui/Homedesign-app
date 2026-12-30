from m1k import *
def small():
  e=rd('e3.png').astype(np.float32);G=cv2.resize(rd('mb1-tray-1.png'),(300,169),interpolation=cv2.INTER_AREA);full=np.zeros_like(e);full[680:849,850:1150]=G
  q=lambda p:[(850+x/2.867,680+y/2.867) for x,y in p]
  A=e.copy()
  # clean table end from the redraw (lower by 13 px there), then the wall over the old tray
  vm=grab(rd('e3.png'),(918,700,990,832),[(940,722),(965,722),(965,820),(940,820)],'v2.png');vm[:,975:]=0;vm[808:,968:]=0
  T=.54;p=lambda x,y:P('mb1',(x,y,T));wall=poly([(885,800),(1080,800),(1080,831),(885,831)]);wl=e[796:802,1000:1050].mean((0,1))
  k=cv2.GaussianBlur(wall,(0,0),2).astype(np.float32)[...,None]/255;ll=e[790:800,880:905].mean((0,1));xx=np.mgrid[0:H,0:W][1].astype(np.float32);t=np.clip((xx-900)/50,0,1)[...,None];A=A*(1-k)+(ll*(1-t)+wl*t)*k
  top=poly([p(-2.09,Y+.02),p(-1.62,Y+.02),p(-1.62,Y+.50),p(-2.09,Y+.42)]);k=cv2.GaussianBlur(top,(0,0),1).astype(np.float32)[...,None]/255;c=e[842:846,870:900].mean((0,1));A=A*(1-k)+c*k
  tm=poly(q([(112,362),(255,335),(572,350),(573,374),(420,412),(112,384)]));s=.66;a0=(850+300/2.867,680+362/2.867);b0=(958,825.)
  A=put(A,full,cv2.GaussianBlur(tm,(0,0),.8).astype(np.float32)/255,np.float32([[s,0,b0[0]-s*a0[0]],[0,s,b0[1]-s*a0[1]],[0,0,1]]),np.float32([1,1,1]))
  k=cv2.GaussianBlur(vm,(0,0),.8).astype(np.float32)[...,None]/255;A=A*(1-k)+e*k
  dm=poly(q([(350,345),(400,335),(485,345),(485,375),(400,384),(352,372)]));A=put(A,full,cv2.GaussianBlur(dm,(0,0),.6).astype(np.float32)/255,np.float32([[s,0,b0[0]-s*a0[0]],[0,s,b0[1]-s*a0[1]],[0,0,1]]),np.float32([1,1,1]))
  bed=poly([(880,868),(905,853),(940,842),(980,833),(1020,828),(1150,824),(1150,900),(880,900)]);k=cv2.GaussianBlur(bed,(0,0),1).astype(np.float32)[...,None]/255;A=A*(1-k)+e*k
  cv2.imwrite(S+'e3s.png',A.clip(0,255).astype(np.uint8));return crop('e3s.png',(850,680,1150,849),'in-m1t2.png')
if __name__=='__main__':
  i=small()
  if len(sys.argv)>1: call('mb1-tray-2',[i],"Edit image 1, a detail of a bedroom photo: a tall cream ribbed vase and a very small shallow dish on a small low acacia wood tray on a dark walnut bedside table. The tray and dish were cut out and pasted in and are a little ragged. Redraw them at exactly the same place and exactly the same SMALL size: the tray is a small one, bare dark table top stays visible at its left and right, it must not grow. Flat rectangular tray, rounded corners, thin low rim, warm acacia; tiny round stoneware dish with a straight low wall, matt cream glaze and a thin brown rim, no foot, on the tray right of the vase. The vase stays exactly as it is and stands on the tray with a narrow contact shadow. The dark walnut table top behind and beside the tray is clean, the plaster wall even, the top edge of the cream duvet one smooth soft line. Everything else stays exactly as it is, same framing. One real photograph, no cut edge, no halo, no text.")
