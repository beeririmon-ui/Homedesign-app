"""FB170e: cushion, rack, linen blanket, pouf edge. Pixels come back from the v3 pictures; each pixel goes into the layer it belongs to"""
from b3 import *
import pickle
Z=lambda v,s:MAN['frames'][v]['slots'][s]['z'];DEF=lambda v,s:MAN['frames'][v]['slots'][s]['default']
def cp(v,s,p): return {t:q.copy() for t,q in layers(v,s,p).items()}
def P0(v): return PL[v] if v in PL else fr(A+MAN['frames'][v]['plate'])
def above(v,z,skip=()):   # what the default layers over z do to a pixel: factor, and where an object covers it
  T=np.ones((H,W,3),np.float32);B=np.zeros((H,W),bool)
  for s,w in MAN['frames'][v]['slots'].items():
    if w['z']<=z or s in skip: continue
    o=row(v,s,w['default'])
    if o.get('in_plate'): continue
    q=layers(v,s,o['product']);B|=q['object'][...,3]>0
    if 'dark' in q: T=T*np.maximum(q['dark'][...,:3],1)/255
    if 'light' in q: T=T/(1-q['light'][...,:3]/255*.9999)
  return T,B
def toplate(v,m):
  T,B=above(v,-1);m=m&~B;PL[v]=np.where(m[...,None],(V3[v]/T).clip(0,255).round(),P0(v));return m.sum()
def under(v,s):   # default picture below the object of slot s, with the maps of s on it
  u=comp(v,upto=Z(v,s));L=layers(v,s,DEF(v,s))
  if 'dark' in L: u=u*(L['dark'][...,:3]/255)
  if 'light' in L: u=np.minimum(u/(1-L['light'][...,:3]/255*.9999),255)
  return u
def softcol(v,s,al,z,ref,lim=30):   # ref: clean product colour; the exact v3 value is kept as far as it stays near it
  T,_=above(v,z);u=under(v,s);a=al[...,None];c=np.where(a>.02,(V3[v]/T-(1-a)*u)/np.maximum(a,.02),0);k=lim*a+4;return np.clip(c,ref-k,ref+k).clip(0,255)
yl_=lambda x:np.interp(x.ravel(),[1236,1242,1258,1275],[918,916.4,914.4,912.6]).reshape(x.shape).astype(np.float32)
def cushion():
  v='mb0';p=DEF(v,'cushions');L=cp(v,'cushions',p);o=L['object'];a=o[...,3]/255
  low=[(1236,918),(1242,916.4),(1258,914.4),(1275,912.6),(1300,911.4),(1325,911),(1350,911.6),(1375,912.4),(1410,912.6),(1440,912.6),(1457,913),(1480,914.6),(1497,917.4),(1513,921.4),(1527,925)]
  rt=[(1534,925),(1528,916.6),(1520,901),(1508.5,877.5),(1497.6,850.5)]
  new=P2([(1190,700),(1600,700),(1600,851)]+[(1497.6,850.5)]+rt[::-1][1:]+[(1530,925.6)]+low[::-1]+[(1190,918)],.55)
  zone=G(np.float32((yy>903)|((yy>851)&(xx>1495))),.01);z_=(yy>903)&(xx>1239)|(yy>853)&(xx>1480)
  fullm=np.uint8(a>.5);fullm[(yy>850)&(yy<930)&(xx>1244)&(xx<1540)]=1
  al=np.where(z_,new*np.where(xx<1246,np.maximum(a,cv2.dilate(np.float32(a>.5),EL(3))*np.float32(yy>909)),1),a*1.);al=np.where((xx>1240)&(xx<1530)&(yy>890)&~z_,np.maximum(al,1),al);al[al<.02]=0
  near=(cv2.erode(np.float32(al),EL(5))>.98);ref=grow(V3[v],near&(yy>840),8);ex=softcol(v,'cushions',al,36,ref)
  band=G(np.float32(((yy>897)&(xx>1247)|((yy>846)&(xx>1470)))),2.5)[...,None];col=np.where(al[...,None]>.985,V3[v],ex);o2=np.where(z_[...,None],col,o[...,:3]*(1-band)+V3[v]*band)
  n=np.dstack([o2,al*255]);n[al==0]=0
  # the grey-blue strip beside the corner: shade map is smooth, the pixels under it come from v3
  L['object']=n.round();ED[(v,'cushions',p)]=L
  D=L['dark'];sm=G(D[...,:3],2.);w=G(np.float32((yy>903)&(xx>1420)&(xx<1475)),2)[...,None];D[...,:3]=D[...,:3]*(1-w)+np.maximum(sm,D[...,:3])*w
  m=(al<=.98)&(((yy>905)&(yy<934)&(xx>1238)&(xx<1560))|((yy>850)&(yy<934)&(xx>1494)&(xx<1562)));T,_=above(v,-1);rt_=(xx>1494);k=toplate(v,m&(~rt_|(yy>913)&(lum(V3[v])>75)&(T.min(2)>.35)))
  yl=np.interp(xx[0],[p_[0] for p_ in low],[p_[1] for p_ in low])[None];src=(yy>yl+2.2)&(yy<yl+14)&(xx>1236)&(xx<1530)&(al<.02);h=(yy>yl-np.where(xx<1266,.8,2.5))&(yy<=yl+2.2)&(xx>1240)&(xx<1526)
  P=P0(v);PL[v]=np.where(h[...,None],grow(P,src,14),P);o=L['object'];e=(al>0)&(al<.985)&(yy>903)&(xx>1236)&(xx<1530);o[...,:3]=np.where(e[...,None],softcol(v,'cushions',al,36,ref),o[...,:3]).round()
  # the black gap between cushion and pillow belongs to this cushion: it goes into its layer, the plate stays as the other cushions know it
  bl=(al<.98)&(xx>1512)&(xx<1562)&(yy>896)&(yy<930)&(lum(V3[v])<34);bl=np.uint8(cv2.morphologyEx(np.uint8(bl),cv2.MORPH_OPEN,EL(3)));f_=np.clip(np.minimum((yy-895)/18,(1562-xx)/24),0,1);sa=np.clip(G(np.float32(bl),.6)*1.0,0,1)*f_*(1-al);o=L['object'];nc=grow(V3[v],bl>0,4);nc=nc*.5+lum(nc)[...,None]*np.float32([.82,.95,1.15])*.5;nw=np.clip(al+sa,0,1);o[...,:3]=np.where((sa>0)[...,None],(o[...,:3]*al[...,None]+nc*sa[...,None])/np.maximum(nw,1e-3)[...,None],o[...,:3]);o[...,3]=np.round(nw*255)
  tk=(xx>1232)&(xx<1262)&(yy>893)&(yy<922)&(al>0);o=L['object'];lv=LAB(V3[v]);gd=(al>.98)&(xx>1232)&(xx<1275)&(yy>888)&(xx>=1241.5)&(yy<yl_(xx)-1.6)&(lv[...,1]<7)&(lv[...,0]>18);o[...,:3]=np.where(tk[...,None],grow(V3[v],gd,16),o[...,:3]);return k
def pillows():   # light pillowcases: under the cushion they end where the duvet begins
  yl=np.interp(xx[0],[1150,1236,1258,1275,1300,1325,1375,1440,1457,1480,1497,1513,1527,1540],[923,918,914.4,912.6,911.4,911,912.4,912.6,913,914.6,917.4,921.4,925,925]);yl=yl[None]-np.where(xx[:1]<1266,.2,1.8)
  for q in('khaki','coconut'):
    p=row('mb0','pillowcases',q)['product'];L=cp('mb0','pillowcases',q);o=L['object'];w=((xx>1238)&(xx<1531));cut=np.clip(yl-yy+.5,0,1);a=o[...,3]/255;ab=(yy<yl)&(yy>880)&w;okk=(yy<906)&(a>.98)&(yy>870);c=grow(o[...,:3],okk&w,22)
    f=np.float32((yy>905)&w);o[...,:3]=o[...,:3]*(1-f[...,None])+c*f[...,None];a=np.where(w&(yy>900),np.maximum(a,np.float32(yy<yl))*cut,a);o[...,3]=a*255;o[a==0]=0;L['object']=o.round();ED[('mb0','pillowcases',p)]=L
POUF=[(2255,1259.5),(2262,1268.5),(2268,1278.5),(2274,1287.5),(2281,1298.5),(2289,1308.5),(2295.5,1318),(2298,1324),(2305,1330),(2313,1336),(2319,1341),(2322.5,1346),(2325,1353),(2329,1360),(2336,1367.5),(2343,1375),(2350,1383),(2359,1393),(2367,1399.5),(2372,1406),(2380,1419),(2385,1430),(2388,1443),(2392,1458),(2394.5,1467),(2399,1474),(2404,1479),(2409,1485),(2415,1498),(2420,1510),(2424,1522),(2426.5,1532)]
def pouf():
  v='mb0';p=DEF(v,'pouf');L=cp(v,'pouf',p);o=L['object'];a=o[...,3]/255;reg=(xx<2440)
  side=P2([(x+.5,y+.5) for x,y in POUF]+[(2720,1532),(2720,1200),(2255,1200)],.5)
  t2=np.maximum(np.float32(fillh(np.uint8(a>.5))),P2([(2250,1260.5),(2262,1259),(2280,1257),(2300,1255.5),(2320,1254.6),(2340,1253),(2342,1300),(2440,1300),(2440,1532),(2250,1532)],.5))
  al=np.where(reg,np.minimum(side,t2),a);al[al<.02]=0
  near=cv2.erode(np.float32(al),EL(3))>.98;ref=grow(V3[v],near,6)
  if 'light' in L: k=G(np.float32((yy>1262)&reg&(cv2.dilate(np.uint8(al>.5),EL(41))>0)),1.)[...,None];L['light'][...,:3]*=(k<.02)
  k=np.float32(reg&(yy>1300));L['dark'][...,:3]=np.where(k[...,None]>0,255-(255-np.maximum(G(L['dark'][...,:3],6),0))*.8,L['dark'][...,:3])
  L['object']=np.dstack([np.where((al>.98)[...,None],V3[v],ref),al*255]);L['object'][al==0]=0;ED[(v,'pouf',p)]=L
  # left of the pouf: green threads to the green blanket, duvet to the plate
  g=cp(v,'throw',DEF(v,'throw'));go=g['object'];l=LAB(V3[v]);m=(side<.98)&(al<.98)&(xx>2225)&(yy>1256)&(cv2.dilate(np.uint8(al>.3),EL(81))>0)&reg&(yy<1532);gr=(l[...,1]<1.2)&(l[...,0]<42)&(xx<2322)&(yy<1385)&m;gr=gr|(m&(go[...,3]>0)&(xx<2322));gr=(cv2.medianBlur(np.uint8(gr),3)>0)&m;T,_=above(v,34,);go[...,:3]=np.where((gr&(al<.02))[...,None],(V3[v]/T).clip(0,255),go[...,:3]);go[...,3]=np.where(gr,255,go[...,3]);ref2=grow(go[...,:3],gr&(al<.02),5);go[...,:3]=np.where((gr&(al>=.02))[...,None],ref2,go[...,:3]);ED[(v,'throw',DEF(v,'throw'))]=dict(g,object=go.round())
  n=toplate(v,m&~gr&(al<.02));q=m&(al>=.02)&~gr;PL[v]=np.where(q[...,None],grow(P0(v),m&~gr&(al<.02),6),P0(v))
  L['object'][...,:3]=np.where(((al>0)&(al<=.98))[...,None],softcol(v,'pouf',al,40,ref),L['object'][...,:3]).round();return n,int(gr.sum())
def duvets():
  xl=np.interp(yy[:,0],[y for _,y in POUF],[x for x,_ in POUF])[:,None]
  for q in('washed','gauze'):
    L=cp('mb0','bedding',q);o=L['object'];l=LAB(o[...,:3]);a=o[...,3]/255;core=(a>.98)&(l[...,0]>44)&(xx>2150)&(yy>1300);core=biggest(cv2.erode(np.uint8(core),EL(7)))>0
    ed=np.array([np.where(core[y])[0].max() if core[y].any() else 0 for y in range(H)],np.float32);w=(yy>1322)&(ed[:,None]>0)&(xx>ed[:,None]-3)&(xx<xl+4);w=np.float32(w);w=np.where((yy>1322)&(xx<xl+4)&(xx>ed[:,None]-8),np.maximum(w,np.clip((xx-ed[:,None]+8)/6,0,1)),0)
    c=grow(o[...,:3],core,30);rs=np.random.default_rng(3).normal(0,1,(H,W)).astype(np.float32);c=c+G(rs,.9)[...,None]*2.2;d=np.clip((xl-xx)/9,0,1);c=c*(.80+.20*d)[...,None]
    e=np.clip(xl+4-xx,0,1)*np.clip((yy-1322)/2,0,1)*np.float32(w>0);n=np.maximum(a,e);o[...,:3]=np.where((w>0)[...,None],o[...,:3]*(1-w[...,None])+c.clip(0,255)*w[...,None],o[...,:3]);o[...,3]=n*255;o[n==0]=0;L['object']=o.round();ED[('mb0','bedding',row('mb0','bedding',q)['product'])]=L
def threads():   # last green pixels of the default blanket that lay in the plate go into the blanket itself
  v='mb0';g=cp(v,'throw',DEF(v,'throw'));o=g['object'];P=P0(v);l=LAB(P);nb=cv2.dilate(np.uint8(o[...,3]>0),EL(25))>0;lump=(xx>484)&(xx<516)&(yy>1190)&(yy<1226)
  m=nb&(o[...,3]==0)&((l[...,1]<.8)&(l[...,0]<62)|(l[...,1]<-1)|(l[...,2]>l[...,1]*3+17))&(yy>1030);far=(cv2.dilate(np.uint8(o[...,3]>0),EL(19))==0)&(yy>1100);rf=LAB(grow(P,far,16).clip(0,255));m|=(cv2.dilate(np.uint8(o[...,3]>0),EL(13))>0)&(o[...,3]==0)&(xx>560)&(xx<2220)&(yy>1200)&(l[...,1]<rf[...,1]-3)&(l[...,2]-l[...,1]>rf[...,2]-rf[...,1]+4);m|=lump&nb&(o[...,3]==0);m=cv2.dilate(np.uint8(m),EL(3))>0;m&=(o[...,3]==0)&(yy>1030);T,B=above(v,34);m&=~B;o[m]=np.dstack([(V3[v]/T).clip(0,255),np.full((H,W),255,np.float32)])[m];g['object']=o.round();ED[(v,'throw',DEF(v,'throw'))]=g
  h=cv2.dilate(np.uint8(m),EL(3))>0;ok=~h&(o[...,3]==0)&nb;PL[v]=np.where(((o[...,3]>0)&h)[...,None],grow(P,ok,10),P).round();P=PL[v].clip(0,255).astype(np.uint8);bx=(slice(1240,1330),slice(2240,2330));sub=P[bx];hd=(layers(v,'pouf',DEF(v,'pouf'))['object'][...,3][bx]>250)|(o[...,3][bx]>250);jk=(np.abs(sub.astype(np.float32)-cv2.medianBlur(sub,25)).max(2)>16)&(yy[bx]>1284)&(yy[bx]<1318)&(xx[bx]<2312);jk=(cv2.dilate(np.uint8(jk),EL(5))>0)&hd;PL[v][bx]=np.where(jk[...,None],cv2.inpaint(sub,np.uint8(jk),7,cv2.INPAINT_TELEA),PL[v][bx]);return int(m.sum())
def linen():
  from blk import linen as f;L=f();o=L['object'];a=o[...,3]/255;b_=LAB(o[...,:3])[...,2];nd=cv2.distanceTransform(np.uint8(a>.5),cv2.DIST_L2,5)<26;a=np.where((xx>2100)&(yy>1225)&nd&(a>0),a*np.clip((b_-11.5)/4,0,1),a);a=np.where((xx>2100)&(yy>1225),a*(cv2.dilate(biggest(a>.4),EL(5))>0),a)
  lk=np.minimum(cv2.dilate(np.float32(a),np.ones((1,7)),anchor=(6,0)),1)*((xx<560)&(yy<1306)&(yy>1130))   # left: 3 px outward, over the last green threads
  e=[(2050,1073),(2073,1086),(2097,1100),(2120,1116),(2145,1134),(2170,1156),(2187,1180),(2202,1204),(2223,1229),(2244,1246.5),(2262,1264),(2276,1283),(2289,1303),(2302,1322)];q=P2(e+[(2302,1531),(2050,1531)],.6);sh_=cv2.warpAffine(q,np.float32([[1,0,-14],[0,1,14]]),(W,H));bd=(xx>2055)&(xx<2300)&(yy<1318);rk=np.where(bd,q*(1-np.clip(sh_,0,1)),0);a=np.where(bd,np.minimum(a,q),a);bad=bd&(cv2.erode(q,EL(7))<.98)
  n=np.maximum(a,np.maximum(cv2.warpAffine(np.float32(a),np.float32([[1,0,-2],[0,1,-1.5]]),(W,H))*((xx<700)&(yy<1306)),rk));n[n<.03]=0;col=grow(o[...,:3],(a>.97)&(LAB(o[...,:3])[...,0]>30)&~bad,14);c=np.where(((a>.97)&(LAB(o[...,:3])[...,0]>30)&~bad)[...,None],o[...,:3],col);o=np.dstack([c,n*255]);o[n==0]=0;n=o[...,3]/255;n=n*(cv2.dilate(biggest(n>.4),EL(5))>0);l=LAB(o[...,:3]);dd=cv2.distanceTransform(np.uint8(n>.5),cv2.DIST_L2,5);co=(dd>20);cm=np.float32(co);dn=G(cm,18)+1e-5;M=[G(l[...,i]*cm,18)/dn for i in range(3)];w=np.clip((20-dd)/10,0,1)*.75*(dn>1e-3)*((xx<1200)|(xx>1720));sp=(xx>2262)&(xx<2300)&(yy>1276)&(yy<1318)&(dd<22)
  for i in(1,2): l[...,i]=l[...,i]*(1-w)+M[i]*w
  l[...,0]=np.where(sp,np.clip(l[...,0],M[0]-7,M[0]+5),l[...,0]);o=np.dstack([BGR(l),n*255]);o[n==0]=0;L['object']=o.round()
def rack():
  v='mb1';p=DEF(v,'magazine-holder');L=cp(v,'magazine-holder',p);o=L['object'];a=o[...,3]/255;B=lambda q,ox:[(2310+(x+ox)/8,1225+y/8) for x,y in q]
  topl=B([(100,68),(200,92),(300,122),(400,149),(500,169),(580,181),(620,197),(700,222),(800,250),(900,275),(1000,293)],100)
  r=B([(195,297),(218,290),(240,311),(290,325),(340,321),(370,305),(410,291),(426,307),(453,345),(446,380),(400,485),(350,605),(300,720),(250,835),(200,940),(150,1055),(100,1170),(50,1290),(20,1360),(18,1385)],900)
  sil=topl+r;x_,y_=r[-1];inn=P2(sil+[(x_,1400),(2322.5,1400),(2322.5,1233)],.55)
  box=(xx>=2323)&(yy<1396)&(yy>1222);line=(xx>2423)|(yy<1290)
  k=np.uint8(a>.5);k=cv2.morphologyEx(k,cv2.MORPH_CLOSE,EL(7));k=np.maximum(k,np.uint8((inn>.5)&box&((yy<1300)|(xx>2432+(1300-yy)*.0)&(xx>2478-(yy-1268)*.45-14))))
  al=np.where(box,np.minimum(np.maximum(np.float32(k),0),np.where(line,inn,1)),np.maximum(a,0))
  h=P2(B([(192,445),(228,424),(268,447),(238,527),(196,622),(150,722),(104,814),(48,945),(-8,1070),(-20,1078),(-62,985),(-10,905),(28,820),(58,720),(98,630),(140,550),(165,490)],900),.5);al=np.where(box,np.minimum(al,1-h),al);al[al<.03]=0
  near=(cv2.erode(np.float32(al),EL(3))>.98);ref=grow(V3[v],near&(xx>2300),6);T,_=above(v,45)
  m=box&(al<.98);L['object']=np.dstack([np.where((al>.98)[...,None],V3[v],ref),al*255]);L['object'][...,:3]=np.where((box|(al>.98))[...,None],L['object'][...,:3],o[...,:3]);ED[(v,'magazine-holder',p)]=L
  # basket / room behind it
  bk=cp(v,'planter',DEF(v,'planter'));bo=bk['object'];ba=np.uint8(bo[...,3]>0);bb=biggest(cv2.morphologyEx(ba,cv2.MORPH_OPEN,EL(7)));bb=cv2.morphologyEx(bb,cv2.MORPH_CLOSE,EL(7))>0;T,_=above(v,22);need=(V3[v]/T).clip(0,255);dm=box&(al<.02);bo[...,3]=np.where(box,np.where(bb,255,0),bo[...,3]);bo[...,:3]=np.where((dm&bb)[...,None],need,bo[...,:3])
  hid=box&bb&(al>=.02);nr=hid&(cv2.dilate(np.uint8(dm&bb),EL(9))>0);bo[...,:3]=np.where(nr[...,None],grow(bo[...,:3],dm&bb,6),bo[...,:3]);bo[bo[...,3]==0]=0;bk['object']=bo.round();ED[(v,'planter',DEF(v,'planter'))]=bk
  n=toplate(v,dm&~bb);q=box&~bb&(al>=.02)&(al<.98);PL[v]=np.where(q[...,None],grow(P0(v),dm&~bb,6),P0(v))
  L['object'][...,:3]=np.where((box&(al>0)&(al<=.98))[...,None],softcol(v,'magazine-holder',al,45,ref),L['object'][...,:3]);L['object'][al==0]=0;L['object']=L['object'].round();return n
def exact(v):   # the default picture is v3 again: every visible pixel of the touched default layers and of the plate takes its exact value
  keep=((yy<903)&(yy>760)&(xx>1190)&(xx<1480)|(yy>900)&(yy<922)&(xx>1190)&(xx<1254)|(yy>760)&(yy<852)&(xx>1190)&(xx<1560)|(xx>1494)&(xx<1565)&(yy>840)&(yy<935)&~((xx<1529)&(yy>913))) if v=='mb0' else ((yy>680)&(yy<880)&(xx>1230)&(xx<1500))
  cov=np.zeros((H,W),bool);d=np.abs(comp(v)-V3[v]).max(2)>2;S_=sorted(MAN['frames'][v]['slots'],key=lambda s:-Z(v,s));T=np.ones((H,W,3),np.float32);n=0
  for s in S_:
    o_=row(v,s,DEF(v,s))
    if o_.get('in_plate'): continue
    k=(v,s,o_['product']);L=layers(*k);o=L['object'];a=o[...,3]
    if k in ED: m=d&~cov&(a>250)&~keep;o[...,:3]=np.where(m[...,None],(V3[v]/T).clip(0,255).round(),o[...,:3]);n+=m.sum()
    if k in ED:   # soft edge: same alpha if a natural colour gives v3, else a firmer one
      q=d&~cov&(a>0)&(a<=250)&~keep
      if q.any():
        u=under(v,s);ref=grow(o[...,:3],a>250,10);tgt=V3[v]/T;done=~q;last=a/255
        firm=s not in('magazine-holder','pouf')
        for t in((None,.5,.75,1.) if firm else (None,)):
          al=a/255 if t is None else np.maximum(a/255,t);c=(tgt-(1-al[...,None])*u)/np.maximum(al,.02)[...,None]
          if not firm: c=np.clip(c,ref-22,ref+22).clip(0,255);okc=~done
          else: okc=(np.abs(c-ref).max(2)<(40 if t!=1. else 999))&~done
          o[...,:3]=np.where(okc[...,None],c.clip(0,255).round(),o[...,:3]);last=np.where(okc,al,last);done|=okc
        if not firm:   # the rest of the difference belongs to what lies behind the edge
          mp=np.ones((H,W,3),np.float32)
          if 'dark' in L: mp=mp*np.maximum(L['dark'][...,:3],1)/255
          if 'light' in L: mp=mp/(1-L['light'][...,:3]/255*.9999)
          A_=(a/255)[...,None];nd=((tgt-A_*o[...,:3])/np.maximum(1-A_,.05)/mp).clip(0,255).round();qq=q&(a<160)&((yy>1262)|(v=='mb1'));b=layers(v,'planter' if v=='mb1' else 'throw',DEF(v,'planter' if v=='mb1' else 'throw'))['object'];on=qq&(b[...,3]>250);b[...,:3]=np.where(on[...,None],nd,b[...,:3]);PL[v]=np.where((qq&(b[...,3]==0))[...,None],nd,P0(v))
        o[...,3]=np.where(q,(last*255).round(),a);a=o[...,3]
    cov|=a>0
    if 'dark' in L: T=T*np.maximum(L['dark'][...,:3],1)/255
    if 'light' in L: T=T/(1-L['light'][...,:3]/255*.9999)
  m=d&~cov&~keep&(T.min(2)>.3)&~((xx>1494)&(xx<1565)&(yy>840)&(yy<935)&(lum(V3[v])<75)&(v=='mb0'));PL[v]=np.where(m[...,None],(V3[v]/T).clip(0,255).round(),P0(v));return int(n),int(m.sum())
def build(): print('cushion',cushion());pillows();print('pouf',pouf());duvets();print('threads',threads());linen();print('rack',rack());print('exact',exact('mb0'),exact('mb1'))
if __name__=='__main__':
  build();pickle.dump((ED,PL),open(S+'fix.pkl','wb'));T=comp
  for v in('mb0','mb1'):
    d=np.abs(T(v)-V3[v]).max(2);print(v,[int((d>t).sum()) for t in(6,12,25)]);wr(f'd-{v}.png',d*6)
  show('f1.jpg',V3['mb0'],T('mb0'),T('mb0',{'pillowcases':'khaki'}),T('mb0',{'pillowcases':'coconut'}),box=(1190,765,1570,945),z=2.6,cols=2)
  show('f2.jpg',V3['mb1'],T('mb1'),T('mb1',{'planter':'tall'}),box=(2300,1220,2500,1410),z=3.6,cols=3)
  q={'bedding':'washed'};b=(2180,1220,2480,1530);l={'throw':'linen'};show('f3.jpg',V3['mb0'],T('mb0'),T('mb0',q),T('mb0',{**q,**l}),T('mb0',l),T('mb0',{**q,'throw':'muslin'}),box=b,z=2.3,cols=3)
  show('f4.jpg',T('mb0',l),T('mb0',{**l,**q}),box=(380,1010,860,1470),z=2)
  show('f5.jpg',T('mb0',{'pouf':'knit'}),T('mb0',{'pouf':'rattan'}),T('mb0',{'pouf':'rattan',**q,**l}),box=b,z=2.3,cols=3)
  P=comp('mb0');import base
  show('z1.jpg',V3['mb0'],P,T('mb0',{'pillowcases':'khaki'}),box=(1235,895,1400,930),z=9,cols=1);show('z2.jpg',V3['mb0'],P,T('mb0',{'pillowcases':'khaki'}),box=(1400,880,1560,935),z=6,cols=1)
  show('z3.jpg',V3['mb1'],T('mb1'),T('mb1',{'planter':'tall'}),box=(2205,1225,2330,1330),z=5,cols=3);show('z4.jpg',T('mb1'),T('mb1',{'planter':'tall'}),box=(2390,1240,2490,1400),z=6,cols=2)
  ED.clear();PL.clear()
  for v in('mb0','mb1'):
    d0=cv2.imread(S+f'd-{v}.png').max(2)/6.;d1=np.abs(comp(v)-V3[v]).max(2);w=(d0>12)&(d0>d1+4);print(v,'worse than v2',w.sum(),'better',((d1>12)&(d1>d0+4)).sum());n,l,st,_=cv2.connectedComponentsWithStats(cv2.dilate(np.uint8(w),np.ones((15,15))));print(sorted([(int(w[l==i].sum()),*[int(x) for x in st[i][:4]]) for i in range(1,n)],reverse=True)[:12])
