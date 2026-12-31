"""collages: the listing cut-out at its computed place and size, on the room with the old item taken out"""
from lib import *
from st import state,G,BX
sys.path.insert(0,R+'scripts/render/room_real')
import geo;PR=geo.P;Y0=17.66;ZC=1.05-(445-.46*H)*(21.05-Y0)/geo.F
def cut(n):
  q=cv2.imread(S+f'cut-{n}.png',-1);a=np.float32(q[...,3])/255;m=np.uint8(a>.5);k,l,s,_=cv2.connectedComponentsWithStats(m);m=l==1+s[1:,4].argmax() if n!='wst4' else m>0;a=a*cv2.dilate(np.uint8(m),np.ones((5,5)));ys,xs=np.where(a>.3);r=(slice(ys.min(),ys.max()+1),slice(xs.min(),xs.max()+1));return np.float32(q[...,:3])[r],a[r]
LF=[None]
def light(im,box,lo,hi,s=5):
  x,y,X,Y=box;g=G(im[...,1],s)[y:Y,x:X];p,q=np.percentile(g,[8,92]);f=np.ones((H,W),np.float32);f[y:Y,x:X]=lo+(hi-lo)*np.clip((g-p)/(q-p+1e-3),0,1);LF[0]=f[...,None]
def clight(v):
  g=fr(A+v+'--v3.png');l=cv2.cvtColor(g/255,cv2.COLOR_BGR2LAB);x,y,X,Y=(1195,780,1540,930) if v=='mb0' else (1262,705,1470,858);m=np.zeros((H,W),np.float32);m[y:Y,x:X]=(l[y:Y,x:X,1]<4);m=cv2.erode(cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((7,7))),np.ones((5,5)))
  n=d=0
  for s in(4,12,40): k=G(m,s)+1e-6;n=n+G(l[...,0]*m,s)/s**4;d=d+k/s**4
  f=n/d;p,q=np.percentile(f[m>0],[15,92]);LF[0]=(.62+.52*np.clip((f-p)/(q-p),0,1))[...,None]
def warp(im,c,a,M,tone=1):
  z=np.sqrt(abs(np.linalg.det(M[:2,:2])));s=max(.1,.42/z);c=G(c,s);a=G(a,s);g=cv2.warpPerspective(c,np.float32(M),(W,H),flags=1,borderMode=1);m=cv2.warpPerspective(a,np.float32(M),(W,H),flags=1)[...,None];g=g*(LF[0] if LF[0] is not None else 1);return im*(1-m)+np.clip(g*np.float32(tone),0,255)*m
def box(im,n,cx,by,w,h=None,rot=0,flip=False,tone=(.8,.85,.9),shear=0):
  c,a=cut(n) if isinstance(n,str) else n
  if flip: c=c[:,::-1];a=a[:,::-1]
  hh,ww=a.shape;sx=w/ww;sy=(h/hh if h else sx);t=np.radians(rot);A0=np.array([[sx,0,-w/2],[0,sy,-sy*hh],[0,0,1.]]);Rm=np.array([[np.cos(t),-np.sin(t)+shear,cx],[np.sin(t),np.cos(t),by],[0,0,1]]);return warp(im,c,a,Rm@A0,tone)
def wall(im,v,n,w,h,tone):
  light(fr(A+v+'--v3.png'),(1100,240,1640,640) if v=='mb0' else (1180,220,1640,580),.66,1.15,9);im=wall_(im,v,n,w,h,tone);LF[0]=None;return im
def wall_(im,v,n,w,h,tone):
  c,a=cut(n);hh,ww=a.shape;q=[PR(v,(-.7+sx*w/2,Y0,ZC+sz*h/2)) for sx,sz in((-1,1),(1,1),(1,-1),(-1,-1))];return warp(im,c,a,cv2.getPerspectiveTransform(np.float32([[0,0],[ww,0],[ww,hh],[0,hh]]),np.float32(q)),tone)
def table(im,v,n,X,Y,w,d,z,tone,ell=False):
  c,a=cut(n);hh,ww=a.shape;q=[PR(v,(X+sx*w/2,Y+sy*d/2,z)) for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))];return warp(im,c,a,cv2.getPerspectiveTransform(np.float32([[0,0],[ww,0],[ww,hh],[0,hh]]),np.float32(q)),tone)
def tint(n,col,k=1.):  # white ceramic -> glaze colour
  c,a=cut(n);g=c.mean(2,keepdims=True)/215;return (np.clip(g,0,1.1)*np.float32(col)*k,a)
LP=dict(mb0=((742,604),(1996,604),5.49,5.49),mb1=((1021,571),(1885,548),3.79,5.2))
def sconce(im,v,n):
  (lx,ly),(rx,ry),sl,sr=LP[v];c,a=cut(n);hh,ww=a.shape
  if n=='sc15': cm,gl=20,232*1.25/1.25;pw=(60/363,67/610);k=20/(232*1000/800);native='R'
  for side,(x,y),s in(('L',(lx,ly),sl),('R',(rx,ry),sr)):
    if n=='sc15': cmw=20*ww/ (0.86*ww);native='R';px,py=.19,.14;up=8
    else: cmw=16*ww/(.70*ww);native='L';px,py=.83,.18;up=3
    w=cmw*s;h=w*hh/ww;f=side!=native;ox=(1-px if f else px);im=box(im,n,x+(.5-ox)*w,y-up*s+(1-py)*h,w,flip=f,tone=(.72,.84,.93))
  return im
def candles(v): return ((1999,1001),(2109,1001),5.95) if v=='mb0' else ((1842,914),(1943,922),5.4)
def disc(im,v,cx,by,s):
  c,a=cut('cateT');w=12*s;im=box(im,(c,a),cx,by,w,w*.2,tone=(.8,.84,.88));c,a=tint('cate',(96,112,150));hh,ww=a.shape;r=(slice(0,int(hh*.42)),slice(int(ww*.36),int(ww*.63)));return box(im,(c[r],a[r]),cx,by-w*.075,w*.25,3.1*s,tone=(.85,.9,.95))
def small(im,v,vase=None,tray=None,dish=None):
  s,vx,vy,dx,dy=(5.95,674,984,746,988) if v=='mb0' else (4.05,955,834,988,833)
  if tray:
    X=-1.805;D=dict(mb0=[(629,981),(775,981),(783,997),(621,997)],mb1=[(922,817),(1012,823),(1021,834),(914,827)])[v];th=9 if v=='mb0' else 6
    f=np.zeros((H,W,1),np.float32);cv2.fillPoly(f,[np.int32([D[3],D[2],(D[2][0]-2,D[2][1]+th),(D[3][0]+2,D[3][1]+th)])],1);im=im*(1-f)+f*np.float32([38,58,92])
    c,a=cut('trlo');hh,ww=a.shape;im=warp(im,c,a,cv2.getPerspectiveTransform(np.float32([[0,0],[ww,0],[ww,hh],[0,hh]]),np.float32(D)),(.75,.8,.85))
  if vase=='nvwa': im=box(im,'nvwa',vx,vy+(6 if v=='mb0' else -5),None or 14*.95*s,23*.95*s,tone=(.8,.84,.88))
  if dish=='diwo': im=box(im,'diwo',dx+ (0 if v=='mb0' else 2),dy+(6 if v=='mb0' else -1),13*.92*s,4.4*1.05*s,tone=(.75,.8,.85))
  if dish=='disu': im=box(im,'disuS',dx,dy,9.5*.95*s,3*1.1*s,tone=(.85,.88,.9));im=box(im,'disu',dx,dy-3*1.1*s*.52,9.5*.93*s,9.5*.27*s,tone=(.95,.98,1.0))
  return im
def cushion(im,v,n):
  if v=='mb0': s,cx,by=6.15,1372,928
  else: s,cx,by=4.75,1366,856
  if n=='cjute': w,h,r=(45*s,45*s*.9,-4) if v=='mb0' else (45*s*.88,45*s*.92,-5)
  else: w,h,r=(50*s,33*s,-5) if v=='mb0' else (50*s*.86,33*s,-7)
  clight(v);im=box(im,n,cx,by,w,h,rot=r,tone=(.8,.86,.92));LF[0]=None;return im
def cell(v,k):
  T=['cushion','plate','sL','sR','nv','cand']
  if k=='k1': im=state(v,T+['tray']);im=wall(im,v,'wahy',.38,.38,(.75,.85,.92));im=sconce(im,v,'sc15');im=small(im,v,'nvwa',1,'diwo');a,b,s=candles(v);im=box(box(im,'cacl',*a,9.5*s,7.3*s*.9),'cacl',*b,9.5*s,7.3*s*.9);return cushion(im,v,'cfray')
  if k=='k2': im=state(v,['cushion','plate','sL','sR','cand','dish'] );im=wall(im,v,'wst4',.90,.70*.9,(.78,.85,.9));im=sconce(im,v,'sc91');im=small(im,v,None,None,'disu');a,b,s=candles(v);im=disc(disc(im,v,*a,s),v,*b,s);return cushion(im,v,'cjute')
  if k=='k3': return fr(A+v+'--v3.png')
  if k in('k4','k5'): return state(v,['cushion'])
  if k in('k6','k7'): return fr(A+v+'--v3.png')
  if k in('k8','k9'): return state(v,['throw','cushion','pouf'] if v=='mb0' else ['throw','bt','cushion','pouf'])
  if k=='k10': im=state(v,['sill']);s,x,y=(6.7,221,918) if v=='mb0' else (4.43,511,778);return box(im,'sitx',x,y,16*s,32*s,tone=(.85,.87,.88) if v=='mb1' else (.8,.8,.8))
  if k=='k11': return state(v,['sill'])
  if k in('k12','k13'):
    im=state(v,['pouf'] if v=='mb0' else ['pouf','rack','basket']);n=k=='k12'
    if v=='mb1': im=box(im,'plta',2520,1396,23*7.2*1.12,40*7.2*1.1,tone=(.7,.75,.8)) if n else box(im,'plno',2545,1392,21*7.2,18.5*7.2,tone=(.7,.75,.8))
    x,y,s=(2455,1545,7.56) if v=='mb0' else (1821,1412,6.92)
    return box(im,'pokn',x,y,50*s,37*s,tone=(.68,.73,.78)) if n else box(im,'pora',x,y,40*s,29*s,tone=(.7,.74,.78))
  if k in('k14','k15'): return state(v,['bt'])
CROP=dict(mb0=dict(U=(500,90,2200,1046),T=(250,292,2450,1530),B=(250,292,2450,1530),N=(0,0,1760,990),F=(1860,1046,2720,1530)),mb1=dict(U=(850,260,2130,980),T=(225,795,1531,1530),B=(240,664,1780,1530),N=(0,0,1500,844),F=(1565,880,2720,1530),E=(0,962,1010,1530)))
KIND=dict(k1='U',k2='U',k3='U',k4='U',k5='U',k6='T',k7='T',k8='B',k9='B',k10='N',k11='N',k12='F',k13='F',k14='E',k15='E')
BX['mb0']['dish']=(708,950,800,1000);BX['mb1']['dish']=(962,812,1032,842)
import st;st.SRC['mb0']['dish']='Z0a';st.SRC['mb1']['dish']='Z1a'
if __name__=='__main__':
  for v in('mb0','mb1'):
    I=[]
    for k in sys.argv[1:]:
      if v=='mb0' and k in('k14','k15'): continue
      im=cell(v,k);wr(f'cell-{v}-{k}.png',im);x,y,X,Y_=CROP[v][KIND[k]];I.append(cv2.resize(im[y:Y_,x:X].clip(0,255).astype(np.uint8),(1000,562),interpolation=3))
    show(f'cells-{v}.jpg',*I,cols=2)
