"""third round: small things that came out too large; fed smaller, tight crops"""
from g5 import *
import g4,g5,col
from st import state
CROP['mb0'].update(RT=(1900,880,2220,1060),SL=(560,535,960,760),SR=(1820,535,2220,760));CROP['mb1'].update(RT=(1740,790,2060,970),SL=(860,495,1260,720),SR=(1700,470,2100,695))
def cnd(v,n,k):
  im=state(v,['cand']);a,b,s=col.candles(v)
  for q in(a,b): im=col.disc(im,v,*q,s*k) if n=='cate' else col.box(im,'cacl',*q,9.5*s*k,7.3*s*k*.95,tone=(.75,.8,.86))
  return im
def tableK(v,k=.82):
  im=state(v,['nv','tray','dish'])
  c=(700,989) if v=='mb0' else (972,826);w=25*(5.95 if v=='mb0' else 4.05)*k;d=17*k if v=='mb0' else 13*k;D_=[(c[0]-w/2+6*k,c[1]-d/2),(c[0]+w/2-6*k,c[1]-d/2+(0 if v=='mb0' else 4)),(c[0]+w/2,c[1]+d/2+(0 if v=='mb0' else 4)),(c[0]-w/2,c[1]+d/2)]
  th=9*k if v=='mb0' else 6*k;f=np.zeros((H,W,1),np.float32);cv2.fillPoly(f,[np.int32([D_[3],D_[2],(D_[2][0]-2,D_[2][1]+th),(D_[3][0]+2,D_[3][1]+th)])],1);im=im*(1-f)+f*np.float32([30,46,74]);cc,a=col.cut('trlo');hh,ww=a.shape
  im=col.warp(im,cc,a,cv2.getPerspectiveTransform(np.float32([[0,0],[ww,0],[ww,hh],[0,hh]]),np.float32(D_)),(.55,.6,.68));s=(5.95 if v=='mb0' else 4.05)
  return col.box(im,'diwo',c[0]+w*.22,c[1]+d*.25,13*s*min(1,k*.96),4.4*s*.9,tone=(.75,.8,.85))
def rust1():
  v='mb1';im=state(v,['cushion']);col.clight(v);im=col.box(im,'cfray',1366,852,50*4.75*.86*.88,33*4.75*.88,rot=-7,tone=(.8,.84,.88));col.LF[0]=None;return im
def lamp91(v,f=.82):
  L_=dict(col.LP);(l,r,a,b)=L_[v];col.LP[v]=(l,r,a*f,b*f);im=col.sconce(state(v,['sL','sR']),v,'sc91');col.LP.update(L_);return im
SM="These are SMALL things on real furniture: keep them exactly as small as they are pasted, the free wood around them stays as wide as it is now. "
g4.D=dict(
s5=dict(cells=lambda:[(cnd('mb1','cacl',.75),'mb1','RT'),(cnd('mb1','cate',.72),'mb1','RT'),(tableK('mb1'),'mb1','L'),(tableK('mb0'),'mb0','L')],
 board=[('L stone candle holder 9.5 cm','cacl-6',(.2,.3,.8,.8)),('M clay disc: shape','cate-2',None),('M clay disc: colour','cate-0',None),('K low wooden tray 25 x 12 cm','trlo-3',None),('K from above','trlo-5',(.1,.4,.85,.65)),('J footed wooden dish 13 cm','diwo-4',None)],
 p=SM+"\nPhotograph 1 (top left): two low oatmeal stone candle holders L on the bedside table: wide shallow dish on a short thick round foot, empty. Photograph 2 (top right): two flat round clay discs M, dusty brown-red, fine rings, a short tube in the middle, lying flat on the bedside table, empty, wood visible all round and between them. Photograph 3 (bottom left) and photograph 4 (bottom right): the narrow low tray K of dark acacia with a thin raised rim, lying flat on the bedside table, and on its right part the small round wooden dish J on ball feet; the left part of the tray is empty. No vase."),
s6=dict(cells=lambda:[(cnd('mb0','cate',.74),'mb0','RT'),(cnd('mb0','cacl',.8),'mb0','RT'),(rust1(),'mb1','J'),(state('mb1',['pouf']),'mb1','F')],
 board=[('L stone candle holder 9.5 cm','cacl-6',(.2,.3,.8,.8)),('M clay disc: shape','cate-2',None),('M clay disc: colour','cate-0',None),('A cushion rust','cfray-0',(.1,.25,.95,.75))],
 p=SM+"\nPhotograph 1 (top left): two flat round clay discs M, dusty brown-red, fine rings, a short tube in the middle, lying flat on the dark bedside table, seen almost from the side, empty. Photograph 2 (top right): two low oatmeal stone candle holders L on the dark bedside table, empty. Photograph 3 (bottom left): the small rust-red cushion A with its short frayed edge on the bed, exactly as small as pasted: leaning back on the two red pillows, its lower edge sunk into the duvet, corners soft and unequal, a small dent and a soft shadow on the pillows behind it; sunny and shaded parts stay where they are. Photograph 4 (bottom right): nothing changes, return it as it is."),
s7=dict(cells=lambda:[(lamp91('mb0'),'mb0','SL'),(lamp91('mb0'),'mb0','SR'),(lamp91('mb1'),'mb1','SL'),(lamp91('mb1'),'mb1','SR')],
 board=[('F wall lamp','sc91-4',None),('F close','sc91-0',None),('F on a wall','sc91-1',None)],
 p="In every photograph one small wall lamp F was cut out and roughly pasted in. Photograph it for real at EXACTLY the same place, outline and size, never larger, the free wall around it stays as wide as it is now: round light-wood plate flat on the wall, round wooden arm with BLACK cable wound round it in four or five turns, a short black cable down to a black cap, a small shade of twisted paper cord: an upper row of cords going down and outward, a horizontal cord ring, then a band with cords in dense V-shaped zigzag, widest in its lower third, open at the bottom, a clear bulb inside. The lamp is lit: warm light through the shade, a soft pool of warm light with faint cord shadows on the plaster wall behind and below it, a soft shadow of the plate and arm to the side. The plaster, the bed, the vase and the window stay as they are. "))
NS=" The wall behind stays exactly as it is: soft even shade, NO new patch of sun, no dried flowers, nothing added."
g4.D['s8']=dict(cells=lambda:[(cnd('mb1','cacl',.98),'mb1','RT'),(cnd('mb1','cate',.86),'mb1','RT'),(cnd('mb0','cacl',.97),'mb0','RT'),(tableK('mb0',.98),'mb0','L')],board=g4.D['s5']['board'],
 p=SM+NS+"\nPhotograph 1 (top left) and photograph 3 (bottom left): two low oatmeal stone candle holders L on the bedside table: wide shallow dish on a short thick round foot, empty. Photograph 2 (top right): two flat round clay discs M, dusty brown-red, fine rings, a short tube in the middle, lying flat on the bedside table, empty. Photograph 4 (bottom right): the narrow low tray K of dark acacia with a thin raised rim, lying flat on the bedside table, and on its right part the small round wooden dish J on ball feet; the left part of the tray is empty. No vase. ")
g4.D['s9']=dict(g4.D['s7'],cells=lambda:[(lamp91(v,1.0),v,c) for v,c in(('mb0','SL'),('mb0','SR'),('mb1','SL'),('mb1','SR'))],p=g4.D['s7']['p']+NS)
if __name__=='__main__':
  from concurrent.futures import ThreadPoolExecutor as T
  for a in sys.argv[1:]: g4.go(a)
