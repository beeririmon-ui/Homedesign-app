"""FB170d: redrawn items -> layers"""
from cut import *
import pickle
def rim(cx,cy,rx,ry): m=np.zeros((H,W),np.uint8);cv2.ellipse(m,(int(cx*16),int(cy*16)),(int(rx*16),int(ry*16)),0,0,360,255,-1,cv2.LINE_AA,4);return G(m/255.,.6)
SHD={('mb0','candle-holders'):dict(q=1.,far=60),('mb1','candle-holders'):dict(q=1.,far=14),('mb1','planter'):dict(q=2.,far=70),('mb1','trinket-dish'):dict(q=.9,far=12)}
def shade(c,E,a,b,q,far):   # everything the model darkened round the item, neutral, smooth, fading out; nothing painted
  r=np.minimum((G(lum(c),.7)+4)/(G(lum(E),.7)+4),1);ok=np.float32(cv2.dilate(np.uint8(a>.02),EL(3))==0);d=cv2.distanceTransform(np.uint8(a<=.4),cv2.DIST_L2,5)
  n=G(ok,q)+1e-4;m=G(r*ok,q)/n;n2=G(ok,q*4)+1e-4;m=np.where(n>.04,m,G(r*ok,q*4)/n2);m=1-(1-m-.02).clip(0,1)*np.clip(1-(d-far*.4)/(far*.6),0,1)
  h,w=a.shape;y,x=np.mgrid[0:h,0:w];m=1-(1-m)*np.clip(np.minimum(np.minimum(x if b[0]>0 else 99,w-1-x if b[2]<W else 99),np.minimum(y,h-1-y if b[3]<H else 99))/16,0,1);return (np.dstack([m**1.02,m,m**.98])*255).round()
def rack():   # bright specks along the rack belong to the basket behind it
  R_='magazine-holder';p=MAN['frames']['mb1']['slots'][R_]['default'];L={k:z.copy() for k,z in layers('mb1',R_,p).items()};o=L['object'];a=np.uint8(o[...,3]>8);reg=(xx>2330)&(xx<2500)&(yy>1225)&(yy<1400);L.update({t:np.where(reg[...,None],np.float32(cv2.medianBlur(L[t].astype(np.uint8),5)),L[t]) for t in('dark','light')});ms=np.uint8(G(biggest(a),1.7)>.56);na=np.where(reg,G(ms,.6),o[...,3]/255);na[na<.03]=0
  m=reg&(a>0)&(na<.995);v3=fr(A+'mb1--v3.png');inn=(cv2.erode(ms,EL(5))>0)&(a>0);col=grow(o[...,:3],inn|~reg&(a>0),6);col=np.where(((xx>2432)&(xx<2462)&(yy>1272)&(yy<1318))[...,None],np.float32(cv2.medianBlur(col.clip(0,255).astype(np.uint8),5)),col)
  B={k_:z.copy() for k_,z in layers('mb1','planter','38x34').items()};D=np.maximum(L['dark'][...,:3],1)/255*1/(1-L['light'][...,:3]/255*.9999);B['object'][m]=np.dstack([(v3/D).clip(0,255).round(),np.full((H,W),255,np.float32)])[m]
  edge=reg&((cv2.erode(ms,EL(3))==0)|(a==0));o[...,:3]=np.where(edge[...,None],col,o[...,:3]);o[...,3]=na*255;o[na==0]=0
  ED[('mb1',R_,p)]=L;ED[('mb1','planter',row('mb1','planter','38x34')['product'])]=B;print('rack specks',m.sum())
def addrow():   # the oval dish joins MB1
  w=MAN['frames']['mb1']['slots']['trinket-dish']
  if not any(DI==o['product'] for o in w['options']): w['options'].append(dict(product=DI,card_id=row('mb0','trinket-dish',DI)['card_id'],object={}));w.pop('other_view_only',None)
def redrawn():
  addrow()
  O=pickle.load(open(S+'cut.pkl','rb'))
  for (v,s,p),(E,c,a,bx) in O.items():
    c=c.copy();kw=dict(near=1.2,far=5,sat=.3,tint=.06,lighten=False);l=None
    if s=='planter': a=np.maximum(a,rim(2535,1117,76,27.5));kw=dict(near=1.6,far=8,sat=.4,tint=.06,lighten=False)
    if s=='trinket-dish': a=P2([(920+x/3,766+y/3) for x,y in[(140,163),(146,155),(160,149),(200,144),(245,147),(262,155),(264,161),(258,170),(245,180),(229,191),(210,197),(185,196),(166,189),(151,176)]],.6);kw=dict(near=1,far=2.5,sat=0,lighten=False,reach=12)
    if s=='candle-holders':
      l=LAB(c);l[...,0]=l[...,0]*(.97 if v=='mb0' else .93);l[...,2]=l[...,2]*(1. if v=='mb0' else .80);l[...,1]*=(1. if v=='mb0' else .8);cc=BGR(l);kw['reach']=0 if v=='mb0' else 12
    a=np.clip((a-.08)/.86,0,1);a[a<.03]=0;M=dict(planter=70).get(s,34);b=(max(0,bx[0][0]-M),max(0,bx[0][1]-M),min(W,bx[-1][2]+M),min(H,bx[-1][3]+M));q=(slice(b[1],b[3]),slice(b[0],b[2]));al=np.zeros_like(a);al[q]=a[q]
    D=shade(c[q],E[q],al[q],b,**SHD[(v,s)]);ob=cc if l is not None else c;o=np.zeros((H,W,4),np.float32);o[q]=np.dstack([rw.spill(ob[q],al[q]).clip(0,255),al[q]*255]);o[al==0]=0;d=np.full((H,W,3),255,np.float32);d[q]=D;ED[(v,s,p)]=dict(object=o.round(),dark=d);m=al>.9;print(v,s,'size px',np.ptp(np.where(al>.5)[1])+1,np.ptp(np.where(al>.5)[0])+1,'LAB',LAB(ob)[m].mean(0).round(1))
def sun():   # MB1: the same window light that lies on the default pouf falls on the two others (same place in the room, bent by their curve)
  d=layers('mb1','pouf','cognac')['object'];l=LAB(d[...,:3]);m=np.float32(d[...,3]>250);L0=np.where(l[...,2]>14,l[...,0],0);base=30.
  s_=np.clip((l[...,0]-base)/26,0,1)*np.float32(l[...,1]>9)*m*np.float32((xx<1790)&(yy>1150));s_=G(cv2.morphologyEx(np.float32(s_),cv2.MORPH_CLOSE,EL(25)),5)
  for p,bx in(('knit',(1625,1130,2015,1430)),('rattan',(1665,1185,1970,1430))):
    L={k:q.copy() for k,q in layers('mb1','pouf',p).items()};o=L['object'];a=o[...,3]/255;ys,xs=np.where(a>.5);x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max();dx=np.where(a.max(1)>0,np.argmax(a>.5,1),0)[:,None].astype(np.float32);ref=np.interp(yy[:,0],[1150,1190,1440],[1612,1612,1625])[:,None]
    k=.62;sx=ref+(xx-dx)/.92;sh=cv2.remap(s_,sx.astype(np.float32),((yy-y0)*(1445-1120)/(y1-y0)*.98+1108).astype(np.float32),1)*np.clip((xx-dx)/16,.35,1)
    sh=sh*np.clip((y1-14-yy)/22,0,1);l=LAB(o[...,:3]);g_=sh*(a>0);l[...,1:]*=.86 if p=='rattan' else 1.;l[...,0]=l[...,0]*(1+(.62 if p=='rattan' else .42)*g_);l[...,1]+=4.5*g_;l[...,2]+=11*g_;l[...,0]=np.where(l[...,0]>90,90+(l[...,0]-90)*.35,l[...,0]);o[...,:3]=np.where(a[...,None]>0,BGR(l),0);ED[('mb1','pouf',row('mb1','pouf',p)['product'])]=L
if __name__=='__main__':
  redrawn();rack()
  A0,A1=comp('mb0',{'candle-holders':'clay'}),comp('mb1',{'candle-holders':'clay'})
  show('p0.jpg',A0[880:1060,1900:2220],A1[800:980,1740:2060],z=3,cols=1)
  show('p1.jpg',comp('mb1',{'planter':'tall'})[950:1530,2100:2720],comp('mb1')[950:1530,2100:2720],z=1.4,cols=2)
  D='suiyuan';show('p2.jpg',comp('mb1',{'trinket-dish':D}),comp('mb1',{'trinket-dish':D,'nightstand-tray':'low-rim'}),comp('mb1'),cv2.warpAffine(comp('mb0',{'trinket-dish':D}),np.float32([[1,0,290],[0,1,-170]]),(W,H)),box=(880,700,1100,860),z=3.4,cols=2)
