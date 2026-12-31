"""every wheel item: where its picture is, which empty state it was drawn on, the box round it"""
from g5 import *
import pickle
# default items: frame -> key -> (slot, box, how)
DEF=dict(mb0=dict(cushion=(1190,765,1560,940),plate=(1225,310,1500,580),sL=(595,545,800,740),sR=(1940,545,2145,740),nv=(620,800,725,1000),dish=(712,958,782,995),cand=(1945,925,2175,1010),sill=(148,700,300,930),pouf=(2235,1235,2706,1530),tray=(575,955,810,1022),basket=(2630,1135,2720,1385)),
mb1=dict(cushion=(1255,695,1475,865),plate=(1295,330,1475,532),sL=(920,535,1055,665),sR=(1840,500,2020,675),nv=(918,703,990,834),dish=(966,814,1010,834),cand=(1792,850,2002,930),sill=(462,630,562,790),pouf=(1592,1060,2060,1450),rack=(2205,1215,2490,1530),bt=(218,1115,730,1530),tray=(905,805,1030,842),basket=(2365,1115,2640,1425)))
O='cushions pillowcases throw bedding curtains framed-art bedside-sconces sill-vase candle-holders nightstand-tray planter nightstand-vase trinket-dish pouf bench-throw magazine-holder'
T5=['cushion','plate','sL','sR','nv','cand']
FL=['cushions-cj-washed-cotton-frayed-rust-orange','cushions-cj-woven-jute-band-45-middle-linen-45x45','cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master-linen-1pcs-30x50']
# option: (frame, slot, product, result, cell, view crop, states removed, box, how)
S1,S2='s1-1.png','k2'
OPT=[
('mb0','cushions',FL[0],'mb0-s1-1.png',3,'U','KH',(1175,735,1570,960)),('mb1','cushions',FL[0],'mb1-s1-1.png',0,'U',T5+['tray'],(1205,665,1510,870)),
('mb0','cushions',FL[1],'r3-1.png',0,'J',['cushion'],(1225,685,1525,955)),('mb1','cushions',FL[1],'r3-1.png',1,'J',['cushion'],(1255,655,1485,875)),
('mb0','cushions',FL[2],'mb0-s1-1.png',2,'U',['cushion'],(1190,755,1565,945)),('mb1','cushions',FL[2],'mb1-s1-1.png',2,'U',['cushion'],(1250,690,1480,870)),
('mb0','framed-art','wall-decor-cj-water-hyacinth-round-38','mb0-s1-1.png',0,'U',T5+['tray'],(1240,325,1490,575)),('mb1','framed-art','wall-decor-cj-water-hyacinth-round-38','r3-1.png',2,'PL',['plate'],(1300,330,1475,530)),
('mb0','framed-art','framed-art-cj-straw-woven-wall-plates-set4-room','mb0-s1-1.png',1,'U',T5+['dish'],(1100,265,1615,630)),('mb1','framed-art','framed-art-cj-straw-woven-wall-plates-set4-room','mb1-s1-1.png',1,'U',T5+['dish'],(1210,280,1570,590)),
]
for v,a,b in(('mb0',(0,1),((620,520,790,760),(1955,520,2130,760))),('mb1',(0,None),((930,500,1060,680),(1840,455,2010,700)))):
  OPT+=[(v,'bedside-sconces','kitchen-sconce-aliexpress-plug-wall-sconce-handcrafted-159685',v+'-s1-1.png',0,'U',T5+['tray'],q) for q in b]
OPT+=[('mb0','bedside-sconces','wall-sconce-aliexpress-handwoven-rattan-wall-lamp-915640','mb0-s1-1.png',1,'U',T5+['dish'],q) for q in((620,540,790,750),(1955,540,2120,750))]
OPT+=[('mb1','bedside-sconces','wall-sconce-aliexpress-handwoven-rattan-wall-lamp-915640','sm-1.png',1,'SC',['sL','sR','cand'],q) for q in((925,530,1055,690),(1845,495,2010,715))]
V='nightstand-vase-cj-wabi-stoneware-flared-23'
OPT+=[('mb0','nightstand-vase',V,'mb0-s1-1.png',0,'U',T5+['tray'],(620,840,735,1000)),('mb1','nightstand-vase',V,'mb1-s1-1.png',0,'U',T5+['tray'],(915,705,1000,832)),
('mb0','trinket-dish','trinket-dish-cj-dark-wood-footed-13-round','mb0-s1-1.png',0,'U',T5+['tray'],(705,935,815,1000)),('mb1','trinket-dish','trinket-dish-cj-dark-wood-footed-13-round','mb1-s1-1.png',0,'U',T5+['tray'],(950,770,1075,832)),
('mb0','trinket-dish','trinket-dish-cj-reactive-glaze-oval-dish-9-suiyuan','sm-1.png',3,'L',['dish'],(705,945,785,1000)),('mb1','trinket-dish','trinket-dish-cj-reactive-glaze-oval-dish-9-suiyuan','sm-1.png',2,'L',['nv','tray'],(975,795,1032,830)),
('mb0','nightstand-tray','nightstand-tray-aliexpress-acacia-wood-rectangular-tray-with-low-rim','mb0-s1-1.png',0,'U',T5+['tray'],(570,960,815,1015)),('mb1','nightstand-tray','nightstand-tray-aliexpress-acacia-wood-rectangular-tray-with-low-rim','sm-1.png',2,'L',['nv','tray'],(885,800,1050,846)),
('mb0','candle-holders','candle-holders-cj-clay-low-pillar-9-5x7','mb0-s1-1.png',0,'U',T5+['tray'],(1960,945,2150,1010)),('mb1','candle-holders','candle-holders-cj-clay-low-pillar-9-5x7','sm-1.png',1,'SC',['sL','sR','cand'],(1795,850,1995,935)),
('mb0','candle-holders','candle-holders-cj-terracotta-spiral-disc-12-brick-red','mb0-s1-1.png',1,'U',T5+['dish'],(1950,945,2165,1010)),('mb1','candle-holders','candle-holders-cj-terracotta-spiral-disc-12-brick-red','mb1-s1-1.png',1,'U',T5+['dish'],(1775,865,2000,935)),
('mb0','sill-vase','vase-cj-textured-white-stoneware','win-1.png',0,'N',['sill'],(150,690,295,930)),('mb1','sill-vase','vase-cj-textured-white-stoneware','win-1.png',2,'N',['sill'],(465,620,560,790)),
('mb0','pouf','pouf-cj-cotton-knit-ball-cover','flo2-1.png',0,'F',['pouf'],(2250,1255,2665,1530)),('mb1','pouf','pouf-cj-cotton-knit-ball-cover','flo2-1.png',2,'F',['pouf','rack','basket'],(1625,1130,2015,1430)),
('mb0','pouf','pouf-cj-rattan-vine-low-stool-a','flo2-1.png',1,'F',['pouf'],(2285,1310,2625,1530)),('mb1','pouf','pouf-cj-rattan-vine-low-stool-a','flo2-1.png',3,'F',['pouf','rack','basket'],(1665,1185,1970,1430)),
('mb1','planter','planter-aliexpress-tall-natural-seagrass-planter-basket-with-rope','flo2-1.png',2,'F',['pouf','rack','basket'],(2405,1060,2680,1410)),('mb1','planter','planter-aliexpress-nordic-style-natural-seagrass-839727','flo2-1.png',3,'F',['pouf','rack','basket'],(2450,1235,2625,1405)),
('mb1','bench-throw','throw-cj-waffle-blanket-200x230-beige','jut-1.png',2,'E',['bt'],(215,1095,745,1530)),('mb1','bench-throw','bench-throw-aliexpress-muslin-6-layer-beige-130x150-556353-beige-200x230','jut-1.png',3,'E',['bt'],(205,1080,745,1530)),
]
# third round replaces the too large ones
CROP['mb0'].update(RT=(1900,880,2220,1060),SL=(560,535,960,760),SR=(1820,535,2220,760));CROP['mb1'].update(RT=(1740,790,2060,970),SL=(860,495,1260,720),SR=(1700,470,2100,695))
CL,CT,TK,DW,L9='candle-holders-cj-clay-low-pillar-9-5x7','candle-holders-cj-terracotta-spiral-disc-12-brick-red','nightstand-tray-aliexpress-acacia-wood-rectangular-tray-with-low-rim','trinket-dish-cj-dark-wood-footed-13-round','wall-sconce-aliexpress-handwoven-rattan-wall-lamp-915640'
OPT=[q for q in OPT if q[2] not in(CL,CT,TK,DW,L9) and not(q[0]=='mb1' and q[2]==FL[0])]+[
('mb1','candle-holders',CL,'s8-1.png',0,'RT',['cand'],(1812,870,1982,928)),('mb0','candle-holders',CL,'s8-1.png',2,'RT',['cand'],(1962,952,2147,1007)),
('mb1','candle-holders',CT,'s8-1.png',1,'RT',['cand'],(1800,888,1988,934)),('mb0','candle-holders',CT,'s6-1.png',0,'RT',['cand'],(1956,974,2158,1015)),
('mb1','nightstand-tray',TK,'s5-1.png',2,'L',['nv','tray','dish'],(910,802,1040,842)),('mb0','nightstand-tray',TK,'s8-1.png',3,'L',['nv','tray','dish'],(620,972,782,1012)),
('mb1','trinket-dish',DW,'s5-1.png',2,'L',['nv','tray','dish'],(966,798,1030,831)),('mb0','trinket-dish',DW,'s8-1.png',3,'L',['nv','tray','dish'],(692,962,776,998)),
('mb1','cushions',FL[0],'s6-1.png',2,'J',['cushion'],(1266,712,1472,878))]+[(v,'bedside-sconces',L9,'s9-1.png',i,c,['sL','sR'],b) for v,i,c,b in(('mb0',0,'SL',(628,548,782,730)),('mb0',1,'SR',(1960,548,2116,730)),('mb1',2,'SL',(940,526,1054,662)),('mb1',3,'SR',(1850,492,2000,670)))]
_K={}
def khaki():
  if 'kh' not in _K: b=state('mb0',['cushion']);_K['kh']=cellof('pil-1.png',0,'mb0','P',b)
  return _K['kh']
def basest(v,rm):
  k=(v,str(rm))
  if k not in _K: _K[k]=khaki() if rm=='KH' else state(v,rm)
  return _K[k]
def src(o):
  v,_,_,res,i,c,rm,_=o;k=(res,i)
  if k not in _K:
    ex=np.zeros((H,W),bool)
    for q in OPT:
      if q[3:5]==(res,i): z=q[7];g_=14;ex[max(0,z[1]-g_):z[3]+g_,max(0,z[0]-g_):z[2]+g_]=1
    _K[k]=cellof(res,i,v,c,basest(v,rm),ex)
  return _K[k],basest(v,rm)
if __name__=='__main__':
  NEW=len(sys.argv)>1
  T_=[];N=[];C=[]
  for v in ([] if NEW else DEF):
    a=fr(A+v+'--v3.png')
    for n,b in DEF[v].items(): m=int(.18*max(b[2]-b[0],b[3]-b[1]))+8;q=(max(0,b[0]-m),max(0,b[1]-m),min(W,b[2]+m),min(H,b[3]+m));C.append(a[q[1]:q[3],q[0]:q[2]]);N.append((v,'def',n,b,q))
  for o in (OPT[-13:] if NEW else OPT):
    r,B=src(o);b=o[7];m=int(.18*max(b[2]-b[0],b[3]-b[1]))+8;q=(max(0,b[0]-m),max(0,b[1]-m),min(W,b[2]+m),min(H,b[3]+m));C.append(r[q[1]:q[3],q[0]:q[2]]);N.append((o[0],o[1],o[2],b,q))
  P=[];
  for i in range(0,len(C),12): P+=isnets(C[i:i+12])
  old=[q for q in pickle.load(open(S+'seg.pkl','rb')) if (q[0][:4]) not in [n[:4] for n in N]] if NEW else []
  pickle.dump(old+[(n,p.astype(np.float16)) for n,p in zip(N,P)],open(S+'seg.pkl','wb'))
  for n,c,p in zip(N,C,P):
    x,y,X,Y=[n[3][k]-n[4][k%2] for k in range(4)];c=c[y:Y,x:X];p=np.clip((p[y:Y,x:X]-.35)/.3,0,1)[...,None];q=np.hstack([c,c*p+np.float32([255,0,255])*(1-p)]);z=min(460/q.shape[1],230/q.shape[0]);q=cv2.resize(q.clip(0,255).astype(np.uint8),None,fx=z,fy=z,interpolation=3);cv2.putText(q,f'{n[0][2]} {n[1][:6]} {n[2][:14]}',(2,12),0,.42,(0,0,255),1);T_.append(q)
  show('segA.jpg',*T_[:26],cols=5);len(T_)>26 and show('segB.jpg',*T_[26:],cols=5)
