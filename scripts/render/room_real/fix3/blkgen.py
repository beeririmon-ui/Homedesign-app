"""FB170e: linen blanket MB0, left part and pouf edge redrawn inside the room"""
from blk0 import *
import contextlib,io
import gen as G2,atlas
G2.S=S;G2.PD=R+'assets/prompts/fb170e-2026-12-31/';CAP=.36
SZ=(2752,1536);CE=[(380,1000,1220,1472),(1700,1000,2540,1472),(510,1015,990,1285),(2040,1120,2520,1390)]
def spent(): return sum(v.get('cost_usd',0) for k,v in G2.g.Ledger(G2.L).d['jobs'].items() if k.startswith('FB170e-'))
def call(name,imgs,prompt,note):   # same call as fix2, own ids and own cap
  import types
  src=open(R+'scripts/render/room_real/fix2/gen.py').read();i=src.index('def call(');j=src.index('\nCR=dict');ns=dict(vars(G2));ns.update(S=S,PD=G2.PD,CAP=CAP,spent=spent);exec(src[i:j].replace('FB170d-','FB170e-').replace('fb170d','fb170e'),ns);ns['call'](name,imgs,prompt,note=note)
P="""Image 1 is a contact sheet of four separate photographs of the same sunlit bedroom, in a 2 x 2 grid with thin white gutters. Image 2 shows the seller's photos of the blanket, only for its cloth. Return image 1 as exactly the same sheet: same grid, same gutters, in each photograph the same camera and framing, the same bed, bedside table, leather pouf, ribbed duvet, and light.
In every photograph a light natural-linen coloured cotton gauze blanket lies over the bed. It was cut out and roughly pasted in: photograph it again for real, lying there. Keep EXACTLY the same outline, the same folds, the same place of the fringe and the same sun patches: the bright warm sunlit part and the shaded part keep their borders and their brightness. The cloth is crinkled multi-layer cotton gauze: small soft puckered squares and fine crinkled rows, visible EVERYWHERE, also on the outer shoulder of the bed and right up to the very edge, following the curve of the bed. Colour everywhere the same natural linen beige as in the middle of the blanket, warm and pale; no green, no grey, no yellow. Short frayed fringe of loose thin cotton threads in the same beige along the lower edge.
Photographs 1 and 3: the left shoulder where the blanket rolls over the edge of the bed in front of the wooden bedside table: a real soft rounded cloth edge with crinkled weave and its folds, no flat strips.
Photographs 2 and 4: the right shoulder beside the leather pouf: clean soft cloth edge and fringe against the pouf and the wall, no dark nibbles.
No cut edges, no halo, no loose bits, nothing extra, no label, no text."""
def mixed():
  L=layers('mb0','throw','linen');o=L['object'].copy();r=rough()['object'];a=o[...,3]/255;d=cv2.distanceTransform(np.uint8(a>.5),cv2.DIST_L2,5)
  w=np.clip((52-d)/14,0,1)*((xx<765)&(yy<1300))+np.clip((9-d)/4,0,1)*((xx>1900)&(yy<1330));w=G(w,3)*np.float32(a>0);k=r[...,3:]/255>.5
  gr=r[...,:3].copy();o[...,:3]=np.where(k,o[...,:3]*(1-w[...,None])+gr*w[...,None],o[...,:3]);o[(xx<420)&(yy<1322)&(yy>1295)]=0;q=dict(object=o,dark=L['dark'])
  im=over(comp('mb0',off=('throw','cushions','pouf')),q);return over(over(im,layers('mb0','cushions','avocado')),layers('mb0','pouf','cognac'))
if __name__=='__main__':
  im=mixed();wr('mixed.png',im);s=np.full((3072,5504,3),255,np.uint8)
  for i,b in enumerate(CE): x,y,w,h=[int(q*2) for q in atlas.pos(i,2,2,SZ)];s[y:y+h,x:x+w]=cv2.resize(im[b[1]:b[3],b[0]:b[2]].clip(0,255).astype(np.uint8),(w,h),interpolation=2)
  wr('in-b1.png',s);wr('in-b1s.jpg',cv2.resize(s,None,fx=.36,fy=.36,interpolation=3))
  T=[cv2.resize(cv2.imread(C+f'ref/thli-{i}.img'),(900,900),interpolation=2) for i in(4,2,0)];wr('ref-b1.jpg',np.hstack(T))
  if sys.argv[1]!='pre': call('blanket-'+sys.argv[1],[S+'in-b1.png',S+'ref-b1.jpg'],P,'boho master MB0: linen blanket, left shoulder and pouf edge')
