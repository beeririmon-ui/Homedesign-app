from pouf import *
TL=row('mb0','throw','linen')['product'];TM=row('mb0','throw','muslin')['product']
def tone(v,p,l):
  if v=='mb1' and p=='linen': l[...,0]=np.where(l[...,0]<82,l[...,0]*1.09+1.2,l[...,0]);l[...,0]=np.where(l[...,0]>84,84+(l[...,0]-84)*.5,l[...,0]);l[...,1]=l[...,1]*.8+.4;l[...,2]=l[...,2]*1.02+.5
  if v=='mb1' and p=='muslin': l[...,0]=l[...,0]*1.12+2.2;l[...,1]=l[...,1]*1.1+2.4;l[...,2]=l[...,2]*1.05+1.8
  if v=='mb0' and p=='muslin': l[...,0]=l[...,0]*1.02+.8
  return l
def mk(v):
  al=np.load(S+f'ta-{v}.npy')
  if v=='mb0':
    e=[(1900,1030),(1920,1034),(1970,1045),(2023,1060),(2050,1075),(2073,1088),(2097,1102),(2120,1118),(2145,1136),(2170,1158),(2186,1183),(2200,1207),(2222,1233),(2242,1248),(2270,1282),(2297,1320)];q=P2(e+[(2297,1530),(1900,1530)],.6);al=np.where(xx>1905,np.where(xx<2297,np.minimum(al,1)*q,al),al);al=np.maximum(al,P2(e+[(2282,1330),(2230,1290),(2150,1210),(2060,1130),(1950,1080),(1900,1070)],.6)*(xx>1902))
  if v=='mb0':
    e=[(900,1016.5),(860,1019),(820,1022.5),(780,1028.5),(755,1036),(735,1044),(707,1057),(690,1060.5),(668,1066),(640,1080),(603,1101),(582,1118),(563,1135),(552,1149),(545,1163),(535,1182),(512,1207),(489,1230),(463,1247),(440,1270),(427,1282),(411,1296),(410,1303)];q=P2(e+[(410,1530),(900,1530)],.6);al=np.where(xx<895,np.where(xx>411,al*q,np.where(yy<1303,0,al)),al);al=np.maximum(al,P2(e[:-2]+[(436,1300),(480,1270),(560,1190),(600,1140),(700,1085),(900,1060)],.6)*(xx<895))
  else:
    e=[(730,915),(715,912),(700,909.5),(680,910),(655,911.5),(640,914.5),(625,919.5),(600,922.5),(565,923.5),(540,924.5),(515,927.5),(500,933.5),(487,942.5),(470,946.5),(445,950.5),(420,958.5),(400,966.5),(380,977.5),(360,991.5),(345,1008.5),(325,1025.5),(312,1038),(300,1055),(281,1072)];q=P2(e+[(283,1084),(283,1530),(730,1530)],.6);al=np.where(xx<720,al*q,al);al=np.maximum(al,P2(e[:-3]+[(330,1040),(400,1020),(520,985),(730,960)],.6)*(xx<725))
  s=np.uint8(al>.5);s=biggest(s);al=np.where(cv2.dilate(s,EL(5))>0,al,0)
  AL[v]=al;return al
def smooth(c,ok):
  k=np.float32(ok);n=np.zeros((H,W,3),np.float32);d=np.full((H,W),1e-12,np.float32)
  for q in(3,8,20,45): g=G(k,q)/q**5;d+=g;n+=np.dstack([G(c[...,i]*k,q) for i in range(3)])/q**5
  return n/d[...,None]
def fix(v,p):
  g=layers(v,'throw','green')['object'];L={k:q.copy() for k,q in layers(v,'throw',p).items()};o=L['object'];ag=g[...,3]/255;ap=o[...,3]/255;l=LAB(o[...,:3]);lg=LAB(g[...,:3])[...,0]
  al=matte(v).copy();s=np.uint8(al>.5);s=biggest(s)
  di=cv2.distanceTransform(s,cv2.DIST_L2,5);ab=((l[...,0]<43)|(l[...,1]>12.5))&(ap>0)&(((xx>1900)&(yy<1300+(xx-2300)*.5))|((xx<760)&(yy<1300-(xx-420)*.6)))&(di<70) if v=='mb0' and p=='linen' else np.zeros((H,W),bool);ab=cv2.morphologyEx(np.uint8(ab),cv2.MORPH_OPEN,EL(3))>0;ab=(cv2.dilate(np.uint8(ab),EL(9))>0)|(ap<.95);core=np.float32((di>22)&(ap>.95)&~ab);n=G(core,16)+1e-5;w=np.dstack([G(l[...,i]*core,16) for i in range(3)])/n[...,None]
  far=n<1e-3;w2=np.dstack([G(l[...,i]*core,45) for i in range(3)])/(G(core,45)+1e-6)[...,None];w=np.where(far[...,None],w2,w)
  if p=='linen': bad=(l[...,0]<w[...,0]*.74)|(l[...,1]<w[...,1]-3.2)|(l[...,2]<w[...,2]-7)|(l[...,1]>w[...,1]+2.8)
  else: bad=(l[...,0]>w[...,0]*1.35+9)|(l[...,1]<w[...,1]-6)|(l[...,0]<5)
  if p=='linen': bad|=(di<8)&((l[...,1]<w[...,1]-1.4)|(l[...,0]<w[...,0]*.86));bad|=di<3
  bad|=ap<.95;zone=(di<(14 if p=='linen' else 9));bad=cv2.dilate(np.uint8(((bad&zone)|ab)&(al>0)),EL(5))>0;ok=(ap>.95)&~bad&(al>.6)
  ok=np.uint8(ok);ok=cv2.morphologyEx(ok,cv2.MORPH_OPEN,EL(3));c=smooth(o[...,:3],ok)
  tx=np.clip((lg+4)/(G(lg*np.float32(ag>.5),5)/np.maximum(G(np.float32(ag>.5),5),1e-3)+4),.72,1.22)**(.6 if p=='linen' else .7)
  edg=np.clip(di/7,0,1);tx=1+(tx-1)*(.35+.65*edg);c=np.where((ok>0)[...,None],o[...,:3],c*tx[...,None]);c=BGR(tone(v,p,LAB(c.clip(0,255))));al[al<.03]=0
  L['dark'][...,:3]=255-(255-L['dark'][...,:3])*(.55 if p=='linen' else 1);dq=row(v,'throw',p)['dark'];ww=np.clip(np.minimum(np.minimum(xx-dq['x'],dq['x']+dq['w']-1-xx),np.minimum(yy-dq['y'],dq['y']+dq['h']-1-yy))/22,0,1)[...,None];L['dark'][...,:3]=255-(255-L['dark'][...,:3])*ww;n_=np.dstack([c,al*255]);n_[al==0]=0;L['object']=n_;ED[(v,'throw',row(v,'throw',p)['product'])]=L;return (bad&(al>0)).sum()
AL={}
def matte(v):
  if v in AL: return AL[v]
  return mk(v)
def clear(v,slot,p,m):   # m: pixels of the room that had been stored in a product layer. they go back into the plate, so no other choice shows crumbs of the default
  k=(v,slot,row(v,slot,p)['product']);L={t:q.copy() for t,q in layers(v,slot,p).items()};m=m&(L['object'][...,3]>0);L['object'][m]=0;ED[k]=L
  v3=fr(A+v+'--v3.png');T=np.ones((H,W,3),np.float32);busy=np.zeros((H,W),bool);LL=[]
  for s,w in MAN['frames'][v]['slots'].items():
    o=row(v,s,w['default'])
    if o.get('in_plate'): continue
    q=layers(v,s,o['product']);busy|=q['object'][...,3]>0
    if 'dark' in q: T*=np.maximum(q['dark'][...,:3],1)/255
    if 'light' in q: T/=1-q['light'][...,:3]/255*.9999
  m&=~busy;P=PL.get(v,fr(A+f'plate-{v}.png')).copy();need=v3/T;over_=(need.max(2)>255)&m;print(v,slot,'to plate',m.sum(),'too bright',over_.sum())
  if over_.any() and 'dark' in L: L['dark'][...,:3]=np.where(over_[...,None],np.minimum(255,L['dark'][...,:3]*need.max(2,keepdims=True)/255),L['dark'][...,:3])
  need=np.where(over_[...,None],need*255/np.maximum(need.max(2,keepdims=True),1),need);PL[v]=np.where(m[...,None],need.clip(0,255).round(),P)
def calm(v,slot,p,M,q=9):   # relight maps keep only soft shade in M; the texture that sat in them goes back into the plate
  k=(v,slot,row(v,slot,p)['product']);L={t:z.copy() for t,z in layers(v,slot,p).items()};ob=np.float32(cv2.dilate(np.uint8(L['object'][...,3]>0),EL(3))==0)
  for t in('dark','light'):
    if t in L:
      X=L[t][...,:3];n=G(ob,q)+1e-3;S_=np.dstack([G(X[...,i]*ob,q) for i in range(3)])/n[...,None];S_=np.where(n[...,None]>.02,S_,X);L[t][...,:3]=(X*(1-M[...,None])+S_*M[...,None]).round()
  ED[k]=L;return k
def back(v,m):   # plate = v3 / maps where no default object lies
  v3=fr(A+v+'--v3.png');T=np.ones((H,W,3),np.float32);busy=np.zeros((H,W),bool)
  for s,w in MAN['frames'][v]['slots'].items():
    o=row(v,s,w['default'])
    if o.get('in_plate'): continue
    q=layers(v,s,o['product']);busy|=q['object'][...,3]>0
    if 'dark' in q: T*=np.maximum(q['dark'][...,:3],1)/255
    if 'light' in q: T/=1-q['light'][...,:3]/255*.9999
  P=PL.get(v,fr(A+f'plate-{v}.png')).copy();m=m&~busy;PL[v]=np.where(m[...,None],(v3/T).clip(0,255).round(),P)
def mb1rest():
  v='mb1';BT=MAN['frames'][v]['slots']['bench-throw']['default'];o=layers(v,'bench-throw',BT)['object'];l=LAB(o[...,:3]);bed=np.uint8(P2([(200,1090),(300,1085),(720,1150),(760,1175),(690,1165),(560,1130),(490,1128),(440,1134),(280,1184),(240,1220),(200,1230)],.3)>.5)>0
  m=(o[...,3]>0)&bed&(l[...,2]<24);m=(cv2.dilate(np.uint8(m),EL(5))>0)&bed&(l[...,2]<35);clear(v,'bench-throw',BT,m)
  M=P2([(180,1040),(320,1050),(800,1140),(800,1250),(700,1195),(560,1130),(490,1128),(440,1134),(280,1184),(180,1200)],3);calm(v,'bench-throw',BT,M);back(v,M>.01)
  M=P2([(1480,1000),(1700,1000),(1640,1130),(1622,1160),(1622,1230),(1480,1330)],3);calm(v,'pouf','cognac',M);back(v,M>.01)
def green(v):
  al=matte(v);clear(v,'throw','green',(al<=.3))
def plate(v):   # what lies hidden under the default fringe: the duvet carried on, not torn bits (invisible in the default state)
  ag=layers(v,'throw','green')['object'][...,3]/255*(matte(v)>.3);al=matte(v);K=np.uint8((ag>.97)&(cv2.erode(np.float32(al),EL(9))<.98)&((yy>1060) if v=='mb0' else (yy>860)));K=K*np.uint8(yy>1060) if v=='mb0' else K
  if v=='mb0': K[:1300,1880:]=0;K[:1290,:700]=0
  band=np.uint8((cv2.dilate(K,EL(25))>0)&(ag>.97));P=PL.get(v,fr(A+f'plate-{v}.png')).astype(np.uint8);ys,xs=np.where(band>0);b=(slice(ys.min()-12,min(H,ys.max()+13)),slice(xs.min()-12,xs.max()+13));q=P.copy();q[b]=cv2.inpaint(P[b],band[b],5,cv2.INPAINT_TELEA)
  P=np.where(band[...,None]>0,q,P);PL[v]=np.float32(P)
if __name__=='__main__':
  from cush import run
  pin();rat();[run(v) for v in('mb0','mb1')]
  for v in('mb0','mb1'):
    green(v);plate(v)
    for p in('linen','muslin'): print(v,p,fix(v,p))
  g=lambda v,p,**k:comp(v,{'throw':p,**k});q=dict(bedding='washed')
  show('g0.jpg',*[g('mb0',p,**k)[1000:1480,1750:2380] for k in({},q) for p in('linen','muslin')],z=1.45,cols=2)
  show('g1.jpg',*[g('mb1',p)[870:1480,900:1560] for p in('linen','muslin')],z=1.45,cols=2)
  show('g4.jpg',*[g('mb0',p,**k)[1030:1480,380:1010] for k in({},q) for p in('linen','muslin')],z=1.45,cols=2)
  print('default',[np.abs(comp(v)-fr(A+v+'--v3.png')).max(2)[950:].max() for v in('mb0','mb1')])
  show('g2.jpg',*[cv2.resize(g(v,p),None,fx=.45,fy=.45,interpolation=3) for v in('mb0','mb1') for p in('muslin','linen')],cols=2)
  show('g3.jpg',*[cv2.resize(cv2.imread(C+f'ref/{k}.img'),(500,500)).astype(np.float32) for k in('thcl-0','thcl-1','thcl-2','thli-0','thli-1','thli-2')],cols=3)
