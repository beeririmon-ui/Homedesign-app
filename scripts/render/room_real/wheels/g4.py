"""second round: windows (curtain full length, pecan blind) and small things"""
from g2 import *
from g2 import D as D0
from st import G,state
import rw
def cellof(res,i,v,c,base,ex=None):
  b=CROP[v][c];o=atlas.back(rd(res),base.clip(0,255).astype(np.uint8),i,b,2,2,SZ).astype(np.float32);e=rw.fit(base,o,b,ex=ex,m=0,thr=26,verbose=f'{res}{i}');r=base.copy();r[b[1]:b[3],b[0]:b[2]]=e;return r
def feather(p,s): m=np.zeros((H,W),np.uint8);cv2.fillPoly(m,[np.int32(p)],255);return G(np.float32(m)/255,s)[...,None]
def curtain(v):
  base=state(v,['sill']);r=cellof('win-1.png',1 if v=='mb0' else 3,v,'N',base)
  if v=='mb0':
    m=feather([(0,0),(590,0),(590,985),(0,985)],3);im=base*(1-m)+r*m;s=r[900:980,365:575];t=np.vstack([s,s[::-1]]*2)[:285]*np.linspace(.9,.45,285)[:,None,None]
    k=feather([(372,975),(572,975),(566,1250),(380,1252)],2);q=im.copy();q[970:1255,365:575]=t;im=im*(1-k)+q*k
    f=feather([(518,1005),(620,1005),(620,1300),(518,1300)],1.5);im=im*(1-f)+base*f
  else:
    m=feather([(0,0),(800,0),(800,838),(0,838)],3);im=base*(1-m)+r*m
    for x0,x1,yb in((0,216,1245),(568,782,1000)):
      s=r[750:834,x0:x1];n=yb-826;t=np.tile(np.vstack([s,s[::-1]]),(4,1,1))[:n]*np.linspace(1,.55,n)[:,None,None];q=im.copy();q[826:yb,x0:x1]=t;k=feather([(x0,828),(x1,828),(x1,yb),(x0,yb)],1.5);im=im*(1-k)+q*k
    bed=feather([(270,1090),(480,925),(620,905),(700,880),(860,838),(1000,820),(1000,1200),(300,1200)],1.5);bn=feather([(-9,1140),(290,1080),(900,1200),(900,1530),(-9,1530)],1.5);o=np.maximum(bed,bn);im=im*(1-o)+base*o
  return im
def pecan(v):
  im=col.cell(v,'k10');l=cv2.cvtColor(np.float32(im)/255,cv2.COLOR_BGR2LAB);k=np.clip((l[...,2]-14)/12,0,1)*np.clip((l[...,2]-l[...,1]*.35-6)/6,0,1)
  p=[(18,0),(330,0),(330,600),(18,600)] if v=='mb0' else [(195,0),(676,0),(680,455),(195,425)];k=G(k,1)*feather(p,1.5)[...,0]
  l[...,0]*=1-.30*k;l[...,1]=l[...,1]*(1-k)+(9+.22*l[...,1])*k;l[...,2]=l[...,2]*(1-k)+(13+.28*l[...,2])*k;im2=cv2.cvtColor(l,cv2.COLOR_LAB2BGR)*255
  if v=='mb1':
    t=rd('ref/cude-0.img');M=cv2.getPerspectiveTransform(np.float32([(111,207),(526,64),(508,614),(69,593)]),np.float32([(277,-100),(656,93),(668,428),(277,392)]));g=cv2.warpPerspective(np.float32(t),M,(W,H),flags=1);a=cv2.warpPerspective(np.ones(t.shape[:2],np.float32),M,(W,H))
    m=feather([(277,-20),(486,-5),(656,93),(668,428),(277,392)],1.2);L=G(im[...,1],7);f=np.clip(L/np.percentile(L[100:350,280:650],60),.55,1.5)[...,None];im2=im2*(1-m)+np.clip(g*np.float32([.62,.68,.78])*f,0,255)*m
    r=feather([(277,392),(668,428),(668,440),(277,404)],1);im2=im2*(1-r)+np.float32([40,62,96])*r;im2=np.where(feather([(262,404),(690,440),(690,470),(262,440)],1)>.5,np.where(np.abs(xx-460)<14,np.float32([40,34,48]),np.float32([226,232,236])),im2) if 0 else im2
  return im2
def plateU(v): return col.wall(state(v,['plate']),v,'wahy',.38,.38,(.75,.85,.92))
def lampU():
  v='mb1';im=col.sconce(state(v,['sL','sR','cand']),v,'sc91');a,b,s=col.candles(v);return col.box(col.box(im,'cacl',*a,9.5*s,7.3*s*.9),'cacl',*b,9.5*s,7.3*s*.9)
def tableU(v):
  if v=='mb0': return col.small(state(v,['dish']),v,dish='disu')
  im=state(v,['nv','tray']);im=col.small(im,v,tray=1);n=fr(A+'mb1--v3.png');m=feather([(925,711),(985,711),(983,760),(976,826),(936,826),(924,760)],1.2);im=im*(1-m)+n*m;return col.small(im,v,dish='disu')
CROP['mb0'].update(C=(0,0,2293,1290),Wn=(0,0,1088,612),L=(520,830,880,1032));CROP['mb1'].update(C=(0,0,2222,1250),Wn=(100,0,1188,612),L=(800,640,1160,842),PL=(1080,250,1720,610),SC=(880,370,2080,1045))
D=dict(
win2=dict(cells=lambda:[(curtain('mb0'),'mb0','C'),(curtain('mb1'),'mb1','C'),(pecan('mb0'),'mb0','Wn'),(pecan('mb1'),'mb1','Wn')],
 board=[('4 linen curtain with tassel edge','culi-0',None),('4 fabric and tassels','culi-2',None),('4 whole curtain','culi-3',None),('3 bamboo blind, pecan','cude-0',None)],
 p="Photograph 1 (top left) and photograph 2 (top right): the upper part of the long natural linen curtain 4 is finished; its lower part was only roughly copied in. Draw the lower part for real: the same curtain, same width and same soft vertical folds, runs on down past the window sill to the floor, with the small cream tassels along its edge, a little darker in the shade below the sill, the hem just above the floor. In photograph 1 it goes down behind the left bedside table. In photograph 2 the left panel goes down behind the wooden bench, and the right panel disappears behind the bed. The bed, bench, table, vase and lamps stay in front and unchanged. The upper part of the curtain, the window without any blind and the empty sill stay as they are.\nPhotograph 3 (bottom left) and photograph 4 (bottom right): the window blind was roughly recoloured or pasted in. Make it the real blind 3: thin flat horizontal bamboo slats in pecan brown, a darker and greyer brown than honey, with fine irregular grain, narrow light gaps where the daylight comes through, thin cords, hanging in the same place down to the same height, the window bars behind it showing as soft darker bands; also where it is seen through the glass of the open window sash. It ends in a slim slatted roll in the same pecan brown. Nothing orange. The window, sill, vase, wall and lamp stay unchanged; the white vase is matt warm white with crackled relief. "),
sm=dict(cells=lambda:[(plateU('mb1'),'mb1','PL'),(lampU(),'mb1','SC'),(tableU('mb1'),'mb1','L'),(tableU('mb0'),'mb0','L')],
 board=[('G braided plate, close','wahy-0',None),('G round braided plate','wahy-2',None),('F wall lamp','sc91-4',None),('F wall lamp, close','sc91-0',None),('L stone candle holder','cacl-6',(.2,.3,.8,.8)),('K low wooden tray','trlo-3',None),('N bowl from the side and from above','disu-0',None),('N bowl (dark one with cream ring)','disu-1',None)],
 p="Products were cut out and roughly pasted in. Photograph each one again for real, at EXACTLY the same place, outline and size as the pasted one, never larger, never taller, with the seller's shape, pattern, material and colour from image 2.\nPhotograph 1 (top left): the round plate G, seen at an angle as this narrow ellipse, flat on the pink wall: wide flat braids of water hyacinth like plaited wheat, golden honey brown with greenish streaks; the sun patch of the wall runs on across it, its upper right part in sun, the rest in soft shade; a thin soft shadow at its right edge.\nPhotograph 2 (top right): the two wall lamps F: round wooden plate, wooden arm with BLACK cable wound round it, black cap; the shade is made of twisted paper cord: a small upper row of cords, then a wide band with cords in dense V-shaped zigzag, a horizontal cord ring between the rows, widest in the lower third; not plain straight rods. Lit, warm glow on the wall. On the bedside table at the right the two LOW oatmeal stone candle holders L, 7 cm high: a wide shallow dish on a short thick round foot; not tall. Everything else stays.\nPhotograph 3 (bottom left): the low dark brown acacia tray K with its thin raised rim lies flat on the bedside table; on it the cream ribbed vase and the small bowl N. Photograph 4 (bottom right): the small bowl N on the wooden tray beside the cream vase. The bowl N is dark brown outside with a clearly visible wide CREAM ring inside below the rim. "))
def go(a):
  n,i=(a.split(':')+['1'])[:2];q=D[n];s=sheet2([(im_,CROP[v][c]) for im_,v,c in q['cells']()],f'in-{n}.png');b=board(q['board'],f'board-{n}.jpg')
  if i!='pre': call(f'{n}-{i}',[s,b],HEAD+q['p']+REAL,size='4K',mx=4096,note='wheels '+n)
if __name__=='__main__':
  for a in sys.argv[1:]: go(a)
