"""cut every option.  opts.py mb0|mb1 -> opt-<view>.pkl"""
from build import *
def tone(c,dL=1.,da=0,db=0,sc=1.,g=None):
  l=LAB(c);l[...,0]*=dL if g is None else g;l[...,1]=l[...,1]*sc+da;l[...,2]=l[...,2]*sc+db;return BGR(np.clip(l,[0,-90,-90],[100,90,90]))
def lum(a,b): return None
def alphaO(o,c,B):
  v,s,p,res,i,cr,rm,b=o;a=isn(v,s,p,b)
  if s=='cushions':
    if 'jute' in p: q=LAB(c);t=np.where((q[...,1]<14)[...,None],c,B);a=G(cv2.erode(cv2.morphologyEx(np.uint8((dmask(t,B,(b[0],b[1],b[2],b[3]),16)>0)&((G(q[...,0],1)>36)|(xx<(1480 if v=='mb0' else 1440)))),cv2.MORPH_OPEN,np.ones((9,9))),np.ones((3,3))),.9)
    elif 'frayed' in p:
      if v=='mb0': a=P2([(1203,792),(1217,788),(1280,796),(1363,799),(1447,791),(1497,777),(1517,768),(1540,774),(1542,786),(1537,811),(1538,840),(1545,877),(1551,918),(1500,917),(1447,917),(1340,917),(1228,918),(1227,898),(1229,865),(1223,836),(1212,811),(1203,800)],1.1)
      else: a=P2([(1285,731),(1300,727),(1310,732),(1345,732),(1380,736),(1425,732),(1440,726),(1456,730),(1457,742),(1449,770),(1446,800),(1452,835),(1453,850),(1447,862),(1437,864),(1420,854),(1400,850),(1360,847),(1320,848),(1290,853),(1273,858),(1273,851),(1279,838),(1284,815),(1288,780),(1287,750)],1.1)
  if s=='cushions' and 'linen-1pcs' in p: a=np.clip((G(a,1.2)-.62)/.36,0,1)
  if s=='framed-art' and 'set4' in p: a=fill(a)
  if s=='bedside-sconces' and 'plug' in p and v=='mb1' and b[0]<1000: a=np.maximum(a,dif(c,B,11,5,3)*P2([(975,530),(1062,530),(1062,585),(1015,585),(1008,612),(998,612),(998,575),(975,568)],1.5))
  if s=='bedside-sconces': a=biggest(a,3) if v=='mb1' else a
  if s=='candle-holders' and 'terracotta' in p and v=='mb1': a=np.maximum.reduce([a,ell(1944,917.5,32.5,10.3),ell(1842.8,910,32,9.6),P2([(1937,903),(1951,903),(1951,916),(1937,916)],.8)])
  if s=='trinket-dish' and 'footed' in p:
    a=np.maximum.reduce([ell(734,976,34,6.5),P2([(700,976),(768,976),(764,983),(750,988),(716,988),(703,982)],.8),ell(718,990,5.8,4.8),ell(749,989,5.8,4.8)]) if v=='mb0' else np.maximum.reduce([ell(998,811,26.3,5.8),P2([(972,811),(1024,811),(1021,818),(1010,822),(984,822),(974,817)],.8),ell(982,823,4.6,4.4),ell(1005,824,5.2,4.6)])
  if s=='nightstand-tray': a=P2([(637,981.5),(766,981.5),(773,999),(766,1005),(640,1005),(629,1000),(631,994)] if v=='mb0' else [(949,812),(1010,817),(1031,819.5),(1032,826),(1006,838),(1000,836),(920,828),(918,821)],.7)
  if s=='nightstand-vase' and v=='mb1': m=a[:,::-1];M=np.float32([[-1,0,2*952.8],[0,1,0]]);am=cv2.warpAffine(a,M,(W,H));hole=P2([(959,794),(1010,794),(1010,838),(957,838)],.8);a=a*(1-hole)+am*hole;a=a*(xx<988)
  if s=='planter': a=biggest(a)
  if s=='bench-throw': d=dif(c,B,12,9,3);p_=P2([(480,1090),(560,1095),(735,1150),(735,1190),(600,1215),(470,1262),(475,1530),(205,1530),(225,1300),(280,1170)],1.5);a=fill(biggest(a*p_*np.minimum(1,d*1.2)))
  if s=='pouf': a=fill(a)
  if s=='nightstand-vase' and v=='mb0': a=a*(xx<712)
  if s=='cushions': low=np.float32((cv2.dilate(np.uint8(a>.5),np.ones((13,3)))>0)&(np.abs(c-B).max(2)>34)&(LAB(c)[...,0]>47)&(yy>(893 if v=='mb0' else 828)));low=np.float32(cv2.morphologyEx(cv2.morphologyEx(np.uint8(low),cv2.MORPH_CLOSE,np.ones((7,7))),cv2.MORPH_OPEN,np.ones((3,9))));a=np.maximum(a,G(low,.7))
  if s=='cushions' and v=='mb0': st_=P2([(1335,899),(1418,899),(1418,922),(1335,922)],.8)*np.float32(LAB(c)[...,0]>40);a=np.maximum(a,G(cv2.morphologyEx(np.uint8(st_>.4),cv2.MORPH_CLOSE,np.ones((5,5))),.7))
  return np.clip(a,0,1)
OM=dict([('cushions',60),('framed-art',60),('bedside-sconces',85),('nightstand-vase',55),('trinket-dish',16),('candle-holders',30),('nightstand-tray',18),('sill-vase',45),('pouf',90),('planter',60),('bench-throw',60)])
ORL={'cushions':dict(sat=0,tint=.12,near=2,far=7,lighten=False),'bedside-sconces':dict(near=1.2,far=2.5,dead=.01),'framed-art':dict(near=1.6,far=3),'pouf':dict(near=2,far=9,sat=.3,tint=.06),'trinket-dish':dict(near=1,far=2,sat=0,lighten=False,reach=10),'nightstand-tray':dict(near=1,far=2,sat=0,lighten=False,reach=9),'bench-throw':dict(near=2,far=8,sat=.3,tint=.06,lighten=False)}
def s8(o): return o[3]=='s8-1.png' and o[4]<3
def post(o,c):
  v,s,p=o[:3]
  if s=='nightstand-vase' and v=='mb1': m=cv2.warpAffine(c,np.float32([[-1,0,2*952.8],[0,1,0]]),(W,H))*np.linspace(.86,.6,40)[np.clip((xx-953).astype(int),0,39)][...,None];h=P2([(959,794),(1010,794),(1010,838),(957,838)],.8)[...,None];return c*(1-h)+m*h
  if s=='candle-holders' and s8(o): return tone(c,.86 if 'clay-low' in p else .84,.8,-1.,sc=.82 if 'clay-low' in p else 1)
  if s=='nightstand-tray':
    x,y,X,Y=(695,976,772,998) if v=='mb0' else (966,803,1030,831);q=[z for z in OPT if z[0]==v and z[1]=='trinket-dish' and z[3:5]==o[3:5]][0];hm=np.uint8(alphaO(q,c,c)>.03);hm=cv2.dilate(hm,np.ones((3,3)));al=np.uint8(alphaO(o,c,c)>.5);im=c.clip(0,255).astype(np.uint8);im[al==0]=c[(985,660) if v=='mb0' else (822,950)].clip(0,255);return np.where(hm[...,None]>0,cv2.inpaint(im,hm,4,cv2.INPAINT_TELEA).astype(np.float32),c)
  if s=='sill-vase' and v=='mb0': return tone(c,1.03,3.2,2.6)
  if s=='sill-vase': return tone(c,1.0,2.2,1.2)
  if s=='pouf':
    y0,y1=(1255,1480) if v=='mb0' else ((1130,1415) if 'knit' in p else (1190,1415))
    t=np.clip((yy-y0)/(y1-y0),0,1);t=np.clip((t-.18)/.5,0,1);t=t*t*(3-2*t);k=(.90-.33*t) if v=='mb0' else (1-.16*t)*(1-.16*np.clip((xx-1760)/220,0,1));return tone(c,g=k,sc=.93,da=2.6+.6*t)
  if s=='planter' : return tone(c,.9,2.4,-.5)
  if s=='cushions' and 'frayed' in p and v=='mb1': return tone(c,1.06,-1,2.5)
  if s=='cushions' and 'linen-1pcs' in p: return tone(c,1.0,.6,1.0) if v=='mb1' else tone(c,1.0,.3,-1.2)
  return c
def bedpoly(v):
  return P2([(838,962),(1169,917),(1385,911),(1692,921),(1914,975),(2160,1150),(2362,1385),(2440,1523),(2442,1534),(262,1534),(300,1410),(484,1225),(716,1053)],1.2) if v=='mb0' else 0
def duvet(v,Pl):
  """duvet area of the empty room (GrabCut from a rough outline)"""
  p=[(838,969),(1169,923),(1385,918),(1692,928),(1908,985),(2154,1154),(2354,1385),(2430,1529),(269,1529),(308,1415),(492,1231),(723,1061)] if v=='mb0' else [(292,1080),(461,949),(831,872),(923,842),(1061,834),(1354,849),(1600,895),(1677,926),(1777,1157),(1733,1190),(1667,1215),(1483,1322),(1415,1390),(1428,1430),(1400,1462),(1233,1478),(1100,1458),(1085,1440),(1067,1385),(933,1347),(838,1338),(828,1300),(818,1262),(880,1245),(883,1222),(292,1088)]
  m=np.zeros((H,W),np.uint8);cv2.fillPoly(m,[np.int32(p)],1);g=np.full((H,W),cv2.GC_BGD,np.uint8);g[cv2.dilate(m,np.ones((31,31)))>0]=cv2.GC_PR_BGD;g[m>0]=cv2.GC_PR_FGD;g[cv2.erode(m,np.ones((35,35)))>0]=cv2.GC_FGD
  l=LAB(Pl);g[(l[...,1]>19)|(l[...,0]<24)]=cv2.GC_BGD
  cv2.grabCut(Pl.clip(0,255).astype(np.uint8),g,None,np.zeros((1,65)),np.zeros((1,65)),4,cv2.GC_INIT_WITH_MASK);k=np.uint8((g==1)|(g==3));k=cv2.morphologyEx(k,cv2.MORPH_OPEN,np.ones((7,7)));k=cv2.morphologyEx(k,cv2.MORPH_CLOSE,np.ones((15,15)));l=LAB(Pl);up=np.uint8((cv2.dilate(k,np.ones((27,27)))>0)&(l[...,0]>46)&(l[...,1]<16)&(yy<(1010 if v=='mb0' else 905)));k=np.maximum(k,up if v=='mb0' else 0*k);k=np.uint8(G(biggest(np.float32(k)),2.5)>.5);return np.float32(k)
def main(v):
  OUT={}
  for o in OPT:
    if o[0]!=v: continue
    c,B=src(o);c=c.copy();s_,p=o[1],o[2];b=o[7];m=OM[s_];bx=bxm(b,m);cr=CROP[v][o[5]];bx=(max(bx[0],cr[0]),max(bx[1],cr[1]),min(bx[2],cr[2]),min(bx[3],cr[3]));s=(slice(bx[1],bx[3]),slice(bx[0],bx[2]))
    if s_=='trinket-dish' and v=='mb0' and 'suiyuan' in p: pass
    if s_=='framed-art' and v=='mb1' and 'hyacinth' in p:   # drawn 14% too narrow for a flat 38 cm disc at this angle: opened to the computed ellipse, wall light and all
      M=np.float32([[1.15,0,1388-1.15*1388],[0,1,0]]);c=cv2.warpAffine(c,M,(W,H),flags=1);B=cv2.warpAffine(B,M,(W,H),flags=1);a=cv2.warpAffine(alphaO(o,src(o)[0],src(o)[1]),M,(W,H),flags=1)
    else: a=alphaO(o,c,B)
    a[a<.06]=0;f=min(60,(bx[3]-bx[1])//3,(bx[2]-bx[0])//3)
    skip=None
    if s_ in('nightstand-vase','trinket-dish','nightstand-tray','candle-holders') or len([1 for q in OPT if q[3:5]==o[3:5]])>1:   # other new things in the same picture are not light
      sk=np.zeros((H,W),bool)
      for q in OPT:
        if q[3:5]==o[3:5] and q is not o: z=q[7];sk[max(0,z[1]-4):z[3]+4,max(0,z[0]-4):z[2]+4]|=(alphaO(q,c,B)>.05)[max(0,z[1]-4):z[3]+4,max(0,z[0]-4):z[2]+4]
      if s_=='nightstand-vase': z=(700,930,820,1004) if v=='mb0' else (956,786,1080,838);sk[z[1]:z[3],z[0]:z[2]]=1
      skip=cv2.dilate(np.uint8(sk),np.ones((7,7)))[s]>0
    kw=dict(ORL.get(s_,{}));cc=c[s]
    if s_=='candle-holders' and s8(o):   # these were drawn with sun on the table: take the light out, keep the shadow
      n=(a[s]<.02)&(cv2.dilate(np.uint8(a[s]>.05),np.ones((25,25)))>0)&(LAB(B[s])[...,0]<40);k=np.median((cc+3)[n]/(B[s]+3)[n],0);cc=np.where(LAB(B[s])[...,:1]<40,(cc+3)/k-3,B[s]);kw=dict(near=1.2,far=2.5,sat=0,tint=.05,lighten=False,reach=16)
    r=rw.relight(cc,B[s],a[s],f,bx,skip=skip,**kw)
    ob=post(o,c)[s];o8=np.dstack([rw.spill(ob,a[s]).clip(0,255),a[s]*255]).round().astype(np.uint8);o8[a[s]==0]=0;D,L_=rw.pair(r);it=dict(box=bx,obj=o8,dark=D,light=L_ if L_.max()>1 else None,z=Zs[s_]);key=(v,s_,p);OUT[key]=joinx(OUT[key],it) if key in OUT else it
  Pl=fr(f'plate-{v}.png');base_full=lambda rm:basest(v,rm)
  # --- throws: same pose as the default, so the same matte
  d=pickle.load(open(S+f'def-{v}.pkl','rb'))
  def put(k,c,a,z,bx=None,dark=None):
    ys,xs=np.where(a>.02);bx=(max(0,xs.min()-2),max(0,ys.min()-2),min(W,xs.max()+3),min(H,ys.max()+3));s=(slice(bx[1],bx[3]),slice(bx[0],bx[2]));q=np.dstack([rw.spill(c[s],a[s]).clip(0,255) if z in(30,34) else c[s].clip(0,255),a[s]*255]).round().astype(np.uint8);q[a[s]<=.02]=0;OUT[k]=dict(box=bx,obj=q,dark=dark[s] if dark is not None else np.full((*a[s].shape,3),255,np.uint8),light=None,z=z)
  at=throwA(v);sh=np.roll(G(at,7),(4,6),(0,1));near=1-.38*np.clip(sh-at*0,0,1);dk=(np.repeat(near[...,None],3,2)*255).round();dk[...,0]=dk[...,0]*.985
  v3=fr(A+v+'--v3.png');i0=0 if v=='mb0' else 2
  for p,i in(('sofa-cover-cj-cotton-muslin-fringe-clay',i0),('throw-cj-cotton-gauze-fringe-200x230-linen',i0+1)):
    c=cellof('thr-1.png',i,v,'T',v3,cv2.dilate(np.uint8(at>.05),np.ones((31,31)))>0)
    if 'linen' in p: l=LAB(c);l[...,1]+=5.2;l[...,2]=l[...,2]*.72+2.5;l[...,0]*=.97;l[...,1]=np.maximum(l[...,1],3.2);l[...,2]=np.minimum(l[...,2],27);c=BGR(l)
    else: l=LAB(c);l[...,1]=np.maximum(l[...,1],4.);c=BGR(l)
    lc=LAB(c)[...,0];lb=LAB(state(v,['throw']))[...,0];q_=G(lc,.4)/np.maximum(G(lb,6),1);co=G(cv2.erode(np.uint8(at>.5),cv2.getStructuringElement(2,(11,11))),1.2);a2=np.maximum(co,at*np.clip(((1.0 if 'linen' in p else .88)-q_)/(.08 if 'linen' in p else .2),0,1))
    put((v,'throw',p),c,np.where((yy<(1080 if v=='mb0' else 1000))|(at>.97)*(a2>.5),at,a2),34,dark=np.minimum(dk,255).astype(np.uint8))
  # --- bedding: the duvet as one full patch, lowest of all
  bs=state(v,['throw','cushion','pouf'] if v=='mb0' else ['throw','bt','cushion','pouf']);du=duvet(v,Pl);wr(f'duvet-{v}.png',du*255);a=G(cv2.dilate(np.uint8(du>.5),np.ones((5,5))),1.)
  l=LAB(Pl);red=G((l[...,1]>22)&(l[...,0]>12),.7);
  for p,i in(('bedding-cj-washed-linen-natural-set-natural-linen',i0),('bedding-cj-cotton-linen-gauze-cover-natural-220x240',i0+1)):
    c=tone(cellof('bed-1.png',i,v,'B',bs,cv2.dilate(np.uint8(du>.5),np.ones((15,15)))>0),1.,1.6,0);lc=LAB(c);e=np.uint8((cv2.dilate(np.uint8(a>.5),np.ones((21,5)))>0)&(lc[...,0]>50)&(lc[...,1]<14)&(yy<(930 if v=='mb0' else 880))&(xx>(960 if v=='mb0' else 1100)));e=G(cv2.morphologyEx(cv2.morphologyEx(e,cv2.MORPH_CLOSE,np.ones((5,5))),cv2.MORPH_OPEN,np.ones((3,7))),.8)
    ab=np.maximum(a*(1-red*(yy<(930 if v=='mb0' else 935))),e)
    if v=='mb0': ab=ab*(1-P2([(1920,968),(1941,984),(1961,999),(1981,1018),(2002,1038),(2100,1038),(2100,900),(1920,900)],1))*(1-P2([(735,1035),(760,1007),(790,986),(820,968),(856,948),(700,900),(600,1035)],1))
    if v=='mb0': ab=np.maximum(ab,P2([(346,1350),(352,1340),(380,1326),(410,1312),(420,1390),(350,1390)],1.5))   # corner of the old duvet that the new one does not fill
    ab=biggest(ab);put((v,'bedding',p),c,ab,5)
  # --- pillowcases: the pillow area of the empty room
  PP=dict(mb0=[[(962,774),(985,771),(1010,778),(1050,791),(1100,794),(1180,794),(1270,791),(1310,784),(1345,773),(1358,772),(1361,800),(1358,860),(1353,915),(1300,917),(1100,918),(972,924),(976,880),(972,840),(962,800)],[(1373,768),(1395,770),(1420,780),(1460,792),(1600,791),(1700,785),(1760,773),(1783,773),(1780,810),(1766,850),(1770,915),(1700,914),(1560,924),(1530,913),(1392,914),(1398,870),(1388,830),(1376,790)]],
   mb1=[[(1125,687),(1145,686),(1190,700),(1230,712),(1270,714),(1320,707),(1355,697),(1375,688),(1380,690),(1376,730),(1372,800),(1362,850),(1240,842),(1104,832),(1120,790),(1130,740)],[(1380,690),(1400,690),(1430,698),(1470,713),(1540,718),(1610,710),(1670,697),(1700,697),(1700,720),(1685,760),(1678,810),(1670,860),(1675,885),(1660,892),(1600,882),(1500,862),(1362,850),(1378,800),(1381,740)]])[v]
  k=np.zeros((H,W),np.uint8);[cv2.fillPoly(k,[np.int32(p)],1) for p in PP];K_=lambda n:cv2.getStructuringElement(2,(n,n));m=np.uint8((cv2.dilate(k,K_(9))>0)&((red>.5)|(cv2.erode(k,K_(11))>0)));m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,K_(7));m=cv2.morphologyEx(m,cv2.MORPH_OPEN,K_(7));wr(f'pil-{v}.png',m*255.)
  a=G(cv2.dilate(m,cv2.getStructuringElement(2,(7,7))),.9);gap=np.zeros((H,W),np.uint8);cv2.fillPoly(gap,[np.int32([(1352,770),(1380,766),(1398,902),(1350,902)] if v=='mb0' else [(1366,684),(1390,684),(1386,852),(1358,852)])],1);bot=np.zeros((H,W),np.uint8)
  if v=='mb0': cv2.fillPoly(bot,[np.int32([(1560,905),(1772,905),(1774,922),(1560,926)])],1)
  a=np.float32(((cv2.dilate(m,K_(9))>0)|(gap>0)|(bot>0))&(cv2.erode(np.uint8(du>.5),K_(7))==0));a=G(a,.9)
  b0=state(v,['cushion'])
  for p,i in(('pillowcases-cj-pure-linen-envelope-pair-48x74-light-khaki-pair',0 if v=='mb0' else 3),('pillowcases-cj-linen-pair-coconut-button',1 if v=='mb0' else 2)):
    c=cellof('pil-1.png',i,v,'P',b0,cv2.dilate(m,np.ones((21,21)))>0);c=tone(c,1.,2.2,-3.5) if 'khaki' in p else tone(c,1.,2.2,3.5);
    if v=='mb1' and 'coconut' in p:
      im=c.clip(0,255).astype(np.uint8);old=[(1672,748.5),(1660,796),(1660,844)];hm=np.zeros((H,W),np.uint8);[cv2.circle(hm,(round(x_),round(y_)),12,1,-1) for x_,y_ in old];f_=cv2.inpaint(im,hm,5,cv2.INPAINT_TELEA).astype(np.float32);f_=np.where(hm[...,None]>0,f_+(c-G(c,3))[:, :][np.clip(yy.astype(int),0,H-1),np.clip(xx.astype(int)-30,0,W-1)]*.8,c);n_=f_.copy()
      for (x_,y_),(ox,oy) in zip([(1675,738),(1664,779),(1660,820),(1662,861)],[old[0],old[1],old[2],old[1]]): M_=np.float32([[1,0,x_-ox],[0,1,y_-oy]]);dm=cv2.warpAffine(np.float32(ell(ox,oy,9.5,9.5,1.2)),M_,(W,H))[...,None];n_=n_*(1-dm)+cv2.warpAffine(c,M_,(W,H))*dm
      c=n_
    put((v,'pillowcases',p),c,a,30)
  # --- curtains: full patches of the window side
  b1=state(v,['sill'])
  if v=='mb0': WX=np.zeros((H,W),bool);WX[:620,:(345 if v=='mb0' else 700)]=1;CX=np.zeros((H,W),bool);CX[:,:(610 if v=='mb0' else 830)]=1;c=cellof('win2-1.png',2,v,'Wn',v3,WX);put((v,'curtains','curtains-decorel-bamboo-roll-pecan'),c,P2([(-9,-9),(338,-9),(338,604),(-9,604)],2),10);c=cellof('win2-1.png',0,v,'C',b1,CX);a=P2([(-9,-9),(596,-9),(596,985),(533,985),(531,1000),(517,1012),(517,1180),(494,1225),(420,1300),(300,1282),(300,1000),(-9,985)],4);a*=1-G(G((cv2.erode(np.uint8(du>.5),np.ones((9,9)))>0)|(at>.6),7)>.5,2.2)
  else: WX=np.zeros((H,W),bool);WX[:480,185:700]=1;CX=np.zeros((H,W),bool);CX[:,:830]=1;c=cellof('r3-1.png',3,v,'Wm',v3,WX);put((v,'curtains','curtains-decorel-bamboo-roll-pecan'),tone(c,.95,0,-2.5),P2([(196,-9),(688,-9),(688,100),(682,462),(620,470),(196,432)],1.5),10);c=cellof('win2-1.png',1,v,'C',b1,CX);a=P2([(-9,-9),(806,-9),(806,868),(700,900),(560,930),(470,950),(300,1070),(285,1090),(0,1140),(-9,1140)],4);a*=1-G(cv2.dilate(np.uint8(du>.5),np.ones((3,3))),1);a*=1-P2([(-9,1144),(180,1096),(344,1080),(420,1110),(420,1300),(-9,1300)],1);a*=1-P2([(838,860),(880,815),(925,810),(1000,820),(1000,900),(838,900)],1)
  put((v,'curtains','pool-cj-linen-look-tassel-curtain'),c,a,10)
  pickle.dump(OUT,open(S+f'opt-{v}.pkl','wb'));print(v,len(OUT))
if __name__=='__main__': main(sys.argv[1])
