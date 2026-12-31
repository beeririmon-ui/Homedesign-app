"""plate + default layers that give v3 back exactly + every option, for one view.  build.py mb0|mb1 -> out-<view>.pkl, plate-<view>.png"""
from items import *
import rw
from st import Z,thrmask
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
SLOT=dict(cushion='cushions',plate='framed-art',sL='bedside-sconces',sR='bedside-sconces',nv='nightstand-vase',dish='trinket-dish',cand='candle-holders',sill='sill-vase',pouf='pouf',tray='nightstand-tray',basket='planter',rack='magazine-holder',bt='bench-throw',throw='throw')
Zs={'bedding':5,'curtains':10,'framed-art':12,'bedside-sconces':14,'sill-vase':15,'candle-holders':20,'nightstand-tray':21,'planter':22,'nightstand-vase':24,'trinket-dish':26,'pillowcases':30,'throw':34,'cushions':36,'bench-throw':38,'pouf':40,'magazine-holder':45}
OLD=json.load(open(R+'assets/renders/room-whole-boho-master-2026-12-30/manifest.json'))
LAB=lambda i:cv2.cvtColor(np.float32(i)/255,cv2.COLOR_BGR2LAB);BGR=lambda l:cv2.cvtColor(np.float32(l),cv2.COLOR_LAB2BGR)*255
def P2(p,s=1.): return feather(p,s)[...,0]
def ell(cx,cy,rx,ry,s=.8): m=np.zeros((H,W),np.uint8);cv2.ellipse(m,(int(cx*16),int(cy*16)),(int(rx*16),int(ry*16)),0,0,360,255,-1,cv2.LINE_AA,4);return G(np.float32(m)/255,s)
def ssm(p,lo=.35,hi=.65): t=np.clip((p-lo)/(hi-lo),0,1);return t*t*(3-2*t)
SEG={ (n[0],n[1],n[2],n[3]):(n[4],p) for n,p in pickle.load(open(S+'seg.pkl','rb'))}
def isn(v,g,k,b): q,p=SEG[(v,g,k,b)];a=np.zeros((H,W),np.float32);a[q[1]:q[3],q[0]:q[2]]=ssm(p.astype(np.float32));w=np.zeros((H,W),np.float32);w[b[1]:b[3],b[0]:b[2]]=1;return a*w
def biggest(a,n=1):
  m=np.uint8(a>.4);k,l,s,_=cv2.connectedComponentsWithStats(m)
  if k<3: return a
  o=1+np.argsort(-s[1:,4])[:n];return a*cv2.dilate(np.uint8(np.isin(l,o)),np.ones((5,5)))
def fill(a):
  m=np.uint8(a>.5);c,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);k=np.zeros_like(m);cv2.drawContours(k,c,-1,1,-1);k=cv2.erode(k,np.ones((3,3)));return np.maximum(a,np.float32(k))
def dif(c,b,thr=14,cl=5,op=3): d=np.uint8(G(np.abs(c-b).max(2),.8)>thr);d=cv2.morphologyEx(d,cv2.MORPH_CLOSE,np.ones((cl,cl)));d=cv2.morphologyEx(d,cv2.MORPH_OPEN,np.ones((op,op)));return G(d,.8)
def throwA(v):
  im=fr(A+v+'--v3.png');l=LAB(im);M=np.uint8(thrmask(v)>.4)
  if v=='mb1': M|=np.uint8((l[...,1]<-1.2)&(P2([(270,1090),(300,1040),(480,915),(620,895),(760,898),(1000,920),(1330,965),(1430,1040),(1300,1000),(900,960),(500,1000)],3)>.3))
  M=cv2.morphologyEx(M,cv2.MORPH_CLOSE,np.ones((5,5)));n,L_,s,_=cv2.connectedComponentsWithStats(M);M=np.uint8(L_==1+s[1:,4].argmax());M=np.uint8(fill(np.float32(M))>.5)
  near=cv2.dilate(M,cv2.getStructuringElement(2,(13,13)));Lb=G(cv2.dilate(np.where(M>0,0,l[...,0]),np.ones((41,41))),9);q=G(l[...,0],.4)/np.maximum(Lb,1);f=np.clip((.74-q)/.28,0,1);f=np.maximum(f,np.clip((l[...,2]-22)/8,0,1)*np.clip((5-l[...,1])/3,0,1))
  core=G(cv2.erode(M,cv2.getStructuringElement(2,(15,15))),1.);a=np.maximum(core,near*f)
  top=(1040 if v=='mb0' else 985);yy_=np.arange(H)[:,None];soft=G(M,.8);t=np.clip((yy_-top)/20,0,1) if v=='mb0' else np.where((xx<470)&(yy_<1075),0,np.where(yy_<1000+ (xx-900)*.25,0,1)).astype(np.float32);gr=np.maximum(G(np.float32((l[...,1]<1.5)|(l[...,0]<30)),.7),G(cv2.erode(M,cv2.getStructuringElement(2,(29,29))),1));return biggest(np.maximum.reduce([core,near*f*(t>0),soft*(1-t)])*np.float32(near>0)*gr)
RACK=[[(2206,1252),(2214,1246),(2224,1251),(2232,1256),(2272,1350),(2326,1418),(2312,1420),(2262,1355)],[(2340,1290),(2365,1287),(2374,1293),(2418,1378),(2463,1480),(2456,1484),(2412,1400),(2360,1302),(2342,1304)],
 [(2468,1264),(2479,1266),(2475,1280),(2420,1400),(2372,1512),(2364,1522),(2353,1515),(2404,1400),(2455,1285),(2449,1276),(2449,1263)],[(2318,1223),(2329,1226),(2322,1245),(2306,1278),(2294,1271)],[(2262,1345),(2273,1356),(2232,1453),(2220,1455),(2217,1446)],
 [(2236,1431),(2250,1435),(2352,1477),(2368,1480),(2362,1493),(2340,1485),(2245,1443),(2236,1441)],[(2314,1411),(2326,1413),(2438,1453),(2441,1465),(2425,1461),(2316,1423)],[(2325,1228),(2336,1232),(2334,1247),(2323,1243)],
 [(2228,1251),(2344,1282),(2350,1298),(2368,1300),(2405,1370),(2412,1396),(2380,1396),(2330,1386),(2290,1371),(2272,1350),(2236,1270)],[(2334,1231),(2450,1261),(2456,1280),(2440,1310),(2400,1345),(2390,1330),(2366,1288),(2340,1285),(2322,1278),(2330,1262)]]
def defalpha(v,k):
  if k=='throw': return throwA(v)
  b=DEF[v][k];a=isn(v,'def',k,b);v3=fr(A+v+'--v3.png')
  if v=='mb0':
    if k=='sL': a=np.maximum.reduce([a,P2([(639,590),(692,590),(692,634),(639,634)],.8),P2([(655,578),(675,578),(675,592),(655,592)],.8),P2([(690,600),(715,600),(715,612),(690,612)],.8)])
    if k=='sR': a=np.maximum(a,P2([(2075,578),(2095,578),(2095,592),(2075,592)],.8))
    if k=='dish': a=np.maximum(ell(747,970,28,6),np.maximum(ell(747,979,27.3,6),P2([(719,970),(775,970),(774,979),(720,979)],.8)))
    if k=='tray': a=P2([(584,991),(600,985),(622,973),(640,971.5),(797,971.5),(799,982),(789,990),(778,1001),(768,1006),(600,1006),(590,1000)],.7)
    if k=='basket': a=np.maximum(P2([(2663,1182),(2720,1178),(2720,1378),(2694,1378),(2692,1340),(2680,1318),(2655,1300),(2643,1282),(2645,1275),(2653,1263),(2660,1225)],.8),dif(v3,state(v,['basket']),16,3,1)*P2([(2632,1138),(2650,1138),(2694,1176),(2698,1208),(2660,1190),(2632,1150)],2))
    if k=='pouf': lv=LAB(v3);g=cv2.morphologyEx(np.uint8((lv[...,1]>8)&(lv[...,0]<62)),cv2.MORPH_OPEN,np.ones((5,5)));a=a*np.where(xx<2345,G(g,.7),1);a=np.maximum(a,P2([(2400,1262),(2560,1262),(2680,1330),(2684,1525),(2440,1525),(2400,1420),(2370,1370)],1))
  else:
    if k=='sL': a=np.maximum.reduce([biggest(a,2),P2([(954.5,561),(975,560),(992,563),(992,592),(954,591)],.8),P2([(965,555),(980,555),(980,562),(965,562)],.8),P2([(992,570),(1004,566),(1004,577),(992,577)],.7),ell(1024,572,16,27)])
    if k=='sR': a=np.maximum.reduce([biggest(a,2),P2([(1925,536),(1945,533),(1965,533),(1979,537),(1977,574),(1925,574)],.8),P2([(1939,525),(1963,525),(1963,535),(1939,535)],.8),P2([(1908,542),(1927,544),(1927,552),(1908,554)],.7)])
    if k=='dish': a=np.maximum(ell(985,822.8,15,2.8),np.maximum(ell(985,827.2,14.7,2.8),P2([(970,823),(1000,823),(999.7,827),(970.3,827)],.7)))
    if k=='tray': a=P2([(915,826),(928,821.5),(1005,821.5),(1019,822.5),(1021,828),(1003,835),(985,836),(960,834),(915,831)],.7)
    if k=='basket': E=state(v,['rack']);a=np.maximum(isn(v,'def',k,b)*(xx>2478),dif(E,state(v,['rack','basket']),14,5,3)*P2([(2375,1130),(2400,1130),(2440,1170),(2560,1165),(2590,1120),(2640,1120),(2635,1200),(2640,1320),(2600,1420),(2430,1420),(2385,1330),(2390,1210)],3));a=fill(a)
    if k=='rack': a=np.maximum.reduce([P2(p,.8) for p in RACK])
    if k=='bt': p=P2([(495,1121),(560,1128),(722,1165),(725,1180),(600,1218),(459,1262),(453,1345),(460,1530),(220,1530),(226,1400),(238,1235),(275,1178),(440,1128)],1.2);d=dif(v3,state(v,['bt']),10,7,3);a=np.maximum(a*(yy>1330)*np.minimum(1,dif(v3,state(v,['bt']),14,3,1)*1.2),d*p*np.where(yy>1335,dif(v3,state(v,['bt']),20,1,1),1));l=LAB(v3);a=a*np.where((yy<1200)&(xx>470),G(cv2.morphologyEx(np.uint8(l[...,2]>22),cv2.MORPH_CLOSE,np.ones((5,5))),.8),1);a=np.maximum(a,P2([(497,1130),(560,1138),(716,1168),(590,1208),(450,1256),(446,1330),(240,1330),(248,1240),(280,1184),(442,1134)],1));a=biggest(a)
    if k=='pouf': a=np.maximum(a,P2([(1625,1290),(1815,1430),(2030,1340),(2030,1200),(1825,1090),(1620,1160)],1))
  return a
def below(v,k):   # the empty picture for one item, any material
  rm=[k]+(['tray'] if 0 else []);z=SRC_(v,k);return z
def SRC_(v,k):
  import st
  s=st.SRC[v].get(k)
  if v=='mb0' and k in('nv','dish','pouf','cushion','throw'): s='Z0b' if k=='throw' else 'Z0a'
  if v=='mb1' and k in('nv','dish'): s='Z1t'
  z=Z(s).copy();z=np.roll(z,-2,0) if v=='mb1' and k=='rack' else z;z[-9:]=z[-18:-9][::-1];return z
MARG=dict(cushion=60,plate=60,sL=85,sR=95,nv=60,dish=22,cand=34,sill=45,pouf=90,tray=22,basket=40,rack=36,bt=60,throw=30)
def bxm(b,m): return max(0,b[0]-m),max(0,b[1]-m),min(W,b[2]+m),min(H,b[3]+m)
RL=dict(sL=dict(near=1.2,far=1.6,dead=.008),sR=dict(near=1.2,far=1.6,dead=.008),plate=dict(near=1.6,far=3.),throw=dict(sat=0,tint=.05,lighten=False,reach=26),cushion=dict(sat=.4,near=1.6,far=6,lighten=False),pouf=dict(near=1.6,far=6,lighten=False),tray=dict(near=1,far=2),dish=dict(near=1,far=2),nv=dict(near=1,far=5))
VX=953.5
OWN=('cushion','throw','pouf','dish','nv')
def main(v):
  v3=fr(A+v+'--v3.png');OUT={};ks=sorted(list(DEF[v])+['throw'],key=lambda k:(-Zs[SLOT[k]],k));S_=v3.copy();st_=[]
  for k in ks:
    b=DEF[v].get(k) or ((380,985,2350,1480) if v=='mb0' else (270,890,1520,1475));B=bxm(b,MARG[k]);s=(slice(B[1],B[3]),slice(B[0],B[2]));a=np.clip(defalpha(v,k),0,1);a[a<.12]=0;al=np.zeros_like(a);al[s]=a[s];a=al
    want=S_.copy();E=SRC_(v,k).copy()
    if v=='mb1' and k=='nv':   # what stands below the vase and the dish: the tray, filled in under their feet
      at=np.clip(defalpha(v,'tray'),0,1);hole=cv2.dilate(np.uint8(((defalpha(v,'nv')>.02)|(defalpha(v,'dish')>.02))&(at>.02)),np.ones((3,3)));E=E*(1-at[...,None])+cv2.inpaint(v3.clip(0,255).astype(np.uint8),hole,3,cv2.INPAINT_TELEA)*at[...,None]
    if v=='mb1' and k=='dish':   # the dish covers the foot of the vase: complete the vase by mirroring its free side
      at=np.clip(defalpha(v,'tray'),0,1)[...,None];hole=cv2.dilate(np.uint8(((defalpha(v,'nv')>.02)|(a>.02))&(at[...,0]>.02)),np.ones((3,3)));T_=E*(1-at)+cv2.inpaint(v3.clip(0,255).astype(np.uint8),hole,3,cv2.INPAINT_TELEA)*at
      MM=np.float32([[-1,0,2*VX],[0,1,0]]);mv=cv2.warpAffine(defalpha(v,'nv')*np.float32(xx<VX),MM,(W,H))[...,None];mc=cv2.warpAffine(v3,MM,(W,H))*np.linspace(.88,.66,26)[np.clip((xx-VX).astype(int),0,25)][...,None];T_=T_*(1-mv)+mc*mv
      z_=G(cv2.dilate(np.uint8(a>.02),np.ones((7,7))),1.)[...,None];E=want*(1-z_)+T_*z_
    if k=='pouf' and v=='mb0': th=G(np.float32(throwA(v)>.05),.8)[...,None]*(1-np.float32(a>.02))[...,None];E=E*(1-th)+want*th
    if k=='bt': ln=G(np.float32(yy<1072+(xx-290)*.179),1.)[...,None]*np.float32(a<=.02)[...,None];E=E*(1-ln)+want*ln
    if k=='throw':   # tone of the empty duvet = tone of the real duvet just outside the fringe; dies out under the cloth
      dd=cv2.distanceTransform(np.uint8(a<=.02),cv2.DIST_L2,5);o1=np.float32((dd>9)&(dd<70)&(np.abs(want-E).max(2)<45));lr=np.log((np.clip(want,0,255)+3)/(np.clip(E,0,255)+3));n=0;d=1e-6
      for q in(9,22): g_=G(o1,q);d=d+g_/q**4;n=n+np.dstack([G(lr[...,i]*o1,q) for i in range(3)])/q**4
      di=cv2.distanceTransform(np.uint8(a>.02),cv2.DIST_L2,5);E=np.clip(E,0,255)*np.exp(np.clip(n/np.float32(d)[...,None],-.35,.35)*np.clip(1-di/70,0,1)[...,None])
    f=min(60,(B[3]-B[1])//3,(B[2]-B[0])//3);r=rw.relight(want[s],E[s],a[s],f if k!='throw' else 16,B,**{**dict(near=1.6,far=6),**RL.get(k,{})})
    if k=='throw': r=(1-.38*np.roll(G(a,7),(4,6),(0,1))[s])[...,None]*np.ones(3,np.float32);r[...,0]*=.99   # one smooth shade: no tuft texture of this duvet may land on another one
    # close to the item the map is the exact ratio, so the plate shows the clean empty room right up to its edge
    d=cv2.distanceTransform(np.uint8(a[s]<=0),cv2.DIST_L2,5);R0,R1={'throw':(3,24),'sL':(45,75),'sR':(45,75),'plate':(18,36),'rack':(-1,0),'cushion':(-1,0),'nv':(-1,0),'dish':(-1,0)}.get(k,(6,12));t=np.clip((d-R0)/(R1-R0),0,1)[...,None];w=np.float32(a[s]>0)[...,None]
    ex=np.log((np.clip(want[s],.6,255))/(np.clip(E[s],.6,255)));lr=np.log(r)*t+np.clip(ex,-3.5,2.5)*(1-t) if k!='throw' else np.log(r);ex=np.clip(ex.mean(2,keepdims=True)+(ex-ex.mean(2,keepdims=True))*(.0 if k in('cushion','throw') else .3),-1.3 if k!='throw' else -.5,.0) if k in OWN[:3] else ex;win=rw.window(B[3]-B[1],B[2]-B[0],*B,max(4,min(f,16)))[...,None];lr=np.where(w>0,np.log(r),lr*win);r=np.exp(lr).astype(np.float32)
    new=want.copy();w1=np.maximum(w,np.float32(t<=0)*np.float32(win>.98))
    if k=='throw': lw,le=LAB(want[s]),LAB(np.clip(E[s],0,255));da_=lw[...,1]-le[...,1];gg=np.uint8(((da_<-3)|((lw[...,2]-le[...,2]>6)&(da_<1.5)))&(d<11));gg=np.float32(cv2.dilate(gg,np.ones((3,3))));w1=np.maximum(w,G(gg,.6)[...,None]);TIPS=cv2.dilate(np.uint8(gg),np.ones((3,3)))>0   # threads outside the matte belong to the cloth, everything else to the bed
    new[s]=E[s]*w1+np.clip(want[s]/r,0,255)*(1-w1);
    if k=='cushion':   # colour part of the shade at most 12%; what is left goes softly into the empty room, so no light neighbour is stained
      Es=np.clip(E[s],0,255);lr=np.log(np.maximum(r,1e-3));g_=lr@np.float32([.114,.587,.299]);dc=cv2.distanceTransform(np.uint8(a[s]<=0),cv2.DIST_L2,5);g_=np.minimum(cv2.GaussianBlur(g_,(0,0),7),0)*np.clip(1-dc/48,0,1) if v=='mb1' else np.minimum(cv2.GaussianBlur(g_,(0,0),3),0);r=np.exp(g_[...,None]*np.float32([1.03,1.,.98]));o_=np.float32(cv2.dilate(np.uint8(a[s]>0),np.ones((5,5)))==0);rs=np.log((np.clip(want[s],0,255)+2)/(Es*r+2));n=0;d=1e-6
      for q in(4,12,40): kk=G(o_,q);d=d+kk/q**4;n=n+np.dstack([G(rs[...,i]*o_,q) for i in range(3)])/q**4
      sm=np.clip(Es*np.exp(np.clip(n/np.float32(d)[...,None],-.5,.5)),0,255);ex_=np.clip(want[s]/r,0,255);lw,le=LAB(want[s]),LAB(Es);rd=np.float32((lw[...,1]>15)|((le[...,1]>15)&(lw[...,0]<38)))*o_;rd=cv2.morphologyEx(rd,cv2.MORPH_OPEN,np.ones((5,5)));rg=np.clip(1-(cv2.distanceTransform(np.uint8(a[s]<=0),cv2.DIST_L2,5)-9)/12,0,1);rd=G(rd,1.2)[...,None]*rg[...,None]
      cn=np.float32((LAB(want[s])[...,0]<LAB(Es)[...,0]-12)&(yy[s]>(893 if v=='mb0' else 850))&(dc<14))*o_;cn=G(cv2.dilate(cn,np.ones((3,3))),.8)[...,None];ex_=ex_*(1-cn)+Es*cn
      out=ex_*(1-rd)+sm*rd;new[s]=np.where(o_[...,None]>0,out,Es);new[s]=new[s]*np.maximum(win,w)+ex_*(1-np.maximum(win,w))
    D,L_=rw.pair(r);st_.append((k,B,a[s],D,L_ if L_.max()>1 else None,want,E[s]));S_=new
  Pl=S_.clip(0,255).round();wr(f'plate-{v}.png',Pl)
  if v=='mb0':  # nothing else to do
    pass
  cur=Pl.astype(np.float32);order={s:w for s,w in OLD['frames'][v]['slots'].items()};deflt={**{s:w['default'] for s,w in OLD['frames']['mb1']['slots'].items()},**{s:w['default'] for s,w in order.items()}}
  for k,B,a,D,L_,want,Eb in st_[::-1]:
    s=(slice(B[1],B[3]),slice(B[0],B[2]));bl=cur[s]*(D.astype(np.float32)/255)
    if L_ is not None: bl=np.minimum(bl/(1-L_.astype(np.float32)/255*.9999),255)
    A8=np.round(a*255)/255;q=A8[...,None];o=np.where(q>0,(want[s]-bl*(1-q))/np.maximum(q,1e-3),0).clip(0,255).round();e=np.abs(bl*(1-q)+o*q-want[s]).max(2)>2.4
    if k in OWN:   # a pixel beside the item joins the object only when it looks like the item, not like its neighbour
      g_=G(np.float32(a>.9),5);oc=G(want[s]*np.float32(a>.9)[...,None],5)/np.maximum(g_,1e-4)[...,None];hu=lambda i:LAB(i)*np.float32([.5,1.4,1.4]);w3=hu(want[s]);e&=(a>(.9 if k=='cushion' else .5))|((a>{'cushion':.2,'pouf':.2}.get(k,-1))&((np.linalg.norm(w3-hu(oc),axis=2)<np.linalg.norm(w3-hu(Eb),axis=2)*.8)&(g_>.01)))
    if k=='cushion': e|=(np.abs(bl*(1-q)+o*q-want[s]).max(2)>6)&(LAB(want[s])[...,0]<LAB(Eb)[...,0]-12)&(yy[s]>(893 if v=='mb0' else 850))&(cv2.dilate(np.uint8(a>.5),np.ones((27,27)))>0)
    if k=='throw': e|=(np.abs(bl*(1-q)+o*q-want[s]).max(2)>2.4)&TIPS
    A8=np.where(e,1,A8);o=np.where(e[...,None],want[s].round(),o);q=A8[...,None];cur[s]=bl*(1-q)+o*q;it=dict(box=B,obj=np.dstack([o,A8*255]).round().astype(np.uint8),dark=D,light=L_,z=Zs[SLOT[k]]);key=(v,SLOT[k],deflt[SLOT[k]]);OUT[key]=joinx(OUT[key],it) if key in OUT else it
  d=np.abs(cur-v3).max(2);print(v,'default rebuild: max',d.max(),'>2.4:',int((d>2.4).sum()),'>6:',int((d>6).sum()),'>12:',int((d>12).sum()));wr(f'reb-{v}.png',cur);wr(f'rebd-{v}.png',np.clip(d*20,0,255))
  pickle.dump(OUT,open(S+f'def-{v}.pkl','wb'))
def joinx(p,q):
  import importlib.util;sp=importlib.util.spec_from_file_location('rwb',R+'scripts/render/room_whole/build.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m.join(p,q)
if __name__=='__main__': main(sys.argv[1])
