"""states of the room: v3 with a set of items removed. Z sources = registered empties"""
from lib import *
import rw
from e2 import BX,G
BX['mb0'].update(tray=(550,935,830,1035),basket=(2610,1115,2720,1400),throw=(380,985,2350,1530))
BX['mb1'].update(pouf=(1560,1035,2074,1480),rack=(2199,1190,2520,1530),tray=(890,800,1050,850),basket=(2345,1100,2660,1450))
SRC=dict(mb0={k:'Z0a' for k in BX['mb0']},mb1={k:'Z1a' for k in BX['mb1']});SRC['mb0'].update(tray='Z0b',basket='Z0b',throw='Z0b');SRC['mb1'].update(tray='Z1b',basket='Z1b')
ALLTOP=dict(mb0=[k for k in BX['mb0'] if k not in('tray','basket','throw')],mb1=[k for k in BX['mb1'] if k not in('tray','basket')])
def prep():
  for v,n,e,exb,rm in(('mb0','Z0a','mb0-ea-1',[(330,1080,540,1320),(2200,360,2500,600)],ALLTOP['mb0']),('mb1','Z1a','mb1-ea-1',[(2030,380,2310,1320)],ALLTOP['mb1']),('mb0','Z0b','mb0-eb-1',[(1140,740,1600,985)],list(BX['mb0'])),('mb1','Z1b','mb1-eb-1',[(1140,740,1600,985),(870,560,1090,870)],list(BX['mb1']))):
    b=fr(A+v+'--v3.png');ex=np.zeros((H,W),bool)
    for q in rm: x,y,X,Y=BX[v][q];ex[y:Y,x:X]=1
    for x,y,X,Y in exb: ex[y:Y,x:X]=1
    Z=rw.fit(b,rw.load(e and S+e+'.png'),(0,0,W,H),ex=ex,m=0,verbose=n)
    np.save(S+n+'.npy',Z.astype(np.float16));wr(n+'.png',Z)
  # MB1: pass a kept rubbish at the bedside table and the lamp foot; pass b has them clean
  a=np.load(S+'Z1a.npy').astype(np.float32);b=np.load(S+'Z1b.npy').astype(np.float32);v3=fr(A+'mb1--v3.png')
  m=np.zeros((H,W),np.float32);cv2.fillPoly(m,[np.int32([(1995,1100),(2100,1100),(2100,1235),(2060,1262),(1995,1262)])],1);cv2.fillPoly(m,[np.int32([(2175,1225),(2300,1225),(2300,1345),(2175,1345)])],1);m=G(m,6)[...,None];a=a*(1-m)+b*m
  # ghost rim on the wall behind the vase
  g=a[704:730,905:985].copy();a[704:730,905:985]=np.linspace(a[703,905:985],a[730,905:985],26);a[704:730,905:985]+=np.random.default_rng(0).normal(0,.8,g.shape)
  # table top without the tray
  t=np.zeros((H,W),np.uint8);cv2.fillPoly(t,[np.int32([(886,822),(925,813.5),(1020,818),(1074,826),(1052,831),(1000,842),(950,850),(880,848)])],1)
  k=G(t,1.)[...,None];yy,xx=np.mgrid[0:H,0:W];wood=a[836:846,862:892].mean((0,1));far=a[822:826,1062:1076].mean((0,1));T=np.clip((yy-813)/30,0,1)[...,None];w=far*(1-T)+wood*T
  n=cv2.GaussianBlur(np.random.default_rng(1).normal(0,1,(H,W)).astype(np.float32),(0,0),sigmaX=9,sigmaY=.8);w=w*(1+n[...,None]*.35);c=a*(1-k)+w*k
  q=BX['mb1']['tray'];r=(slice(q[1]-8,q[3]+8),slice(q[0]-20,q[2]+40));b[r]=c[r]
  np.save(S+'Z1a.npy',a.astype(np.float16));np.save(S+'Z1b.npy',b.astype(np.float16));np.save(S+'Z1t.npy',c.astype(np.float16))
_c={}
def Z(n):
  if n not in _c:_c[n]=np.load(S+n+'.npy').astype(np.float32)
  return _c[n]
def thrmask(v):
  if v=='mb1': m=fr('blanket-mask.png')[...,0]/255
  else:
    l=cv2.cvtColor(rd(A+'mb0--v3.png').astype(np.float32)/255,cv2.COLOR_BGR2LAB);m=np.float32((l[...,1]<-2.5)|((l[...,0]<30)&(l[...,1]<1.5)));k=np.zeros((H,W),np.uint8);cv2.fillPoly(k,[np.int32([(700,1010),(1000,1000),(1400,1010),(2000,1015),(2150,1120),(2270,1270),(2325,1445),(2290,1450),(2140,1340),(1960,1310),(1760,1220),(1690,1240),(1500,1275),(1250,1330),(900,1355),(560,1345),(420,1465),(395,1450),(410,1300),(540,1170),(560,1120)])],1);m*=cv2.dilate(k,np.ones((25,25)))
  return m
def state(v,rm,f=26):
  o=fr(A+v+'--v3.png')
  for n in rm:
    src=SRC[v][n]
    if v=='mb0' and (('tray' in rm and n=='nv') or ('basket' in rm and n=='pouf') or ('throw' in rm and n in('pouf','cushion'))): src='Z0b'
    if v=='mb1' and 'tray' in rm and n in('nv','tray'): src='Z1t'
    if v=='mb1' and 'basket' in rm and n in('rack','pouf'): src='Z1b'
    x0,y0,x1,y1=BX[v][n];z=Z(src)
    if n=='rack': z=np.roll(z,-2,0)
    w=np.zeros((H,W),np.float32)
    if n=='throw': w=G(cv2.dilate(np.uint8(thrmask(v)>.4),cv2.getStructuringElement(2,(35,35))),5)
    else: w[y0:y1,x0:x1]=rw.window(y1-y0,x1-x0,x0,y0,x1,y1,{'rack':10,'pouf':14}.get(n,min(f,(y1-y0)//4)))
    if n=='tray': w*=1
    w=w[...,None];o=o*(1-w)+z*w
  return o
if __name__=='__main__':
  prep()
  for v in('mb0','mb1'): wr(f'P-{v}.png',state(v,['throw','tray','basket']+ALLTOP[v]))
  show('a.jpg',*[cv2.resize(rd(f'P-{v}.png'),None,fx=.65,fy=.65,interpolation=3) for v in('mb0','mb1')],cols=1)
  show('b.jpg',rd('P-mb1.png')[690:870,840:1100],rd('P-mb1.png')[1080:1360,1980:2320],rd('P-mb0.png')[900:1060,520:860],z=2.5)
