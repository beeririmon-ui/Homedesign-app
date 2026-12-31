"""FB170d: load/compose the published layers of the boho master bedroom, edit them, keep every change in E (-> --v2 files)."""
import sys,os,json,cv2,numpy as np
R='/home/user/homedesign-app/';A=R+'assets/renders/room-real-boho-master-2026-12-31/';S='/tmp/claude-0/s/413234451779/scratchpad/fb170d/';C='/tmp/claude-0/s/413234451779/scratchpad/fb170c/'
W,H=2720,1530;MAN=json.load(open(A+'manifest.json'))
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
G=lambda a,s:cv2.GaussianBlur(np.float32(a),(0,0),s)
LAB=lambda i:cv2.cvtColor(np.float32(i)/255,cv2.COLOR_BGR2LAB);BGR=lambda l:cv2.cvtColor(np.float32(l),cv2.COLOR_LAB2BGR).clip(0,1)*255
fr=lambda p:cv2.imread(p).astype(np.float32)
def wr(n,i,q=90): cv2.imwrite(n if n[0]=='/' else S+n,np.clip(i,0,255).round().astype(np.uint8),[1,q] if n.endswith('jpg') else [])
def P2(p,s=1.):
  m=np.zeros((H,W),np.uint8);cv2.fillPoly(m,[np.int32(np.float32(p)*16)],255,cv2.LINE_AA,4);return G(m/255.,s)
def row(v,s,p):
  for o in MAN['frames'][v]['slots'][s]['options']:
    if p in o['product']: return o
  raise KeyError((v,s,p))
def full(d,fill):   # layer file -> full canvas
  i=cv2.imread(d['fileabs'] if 'fileabs' in d else A+d['file'],-1);f=np.full((H,W,i.shape[2]),fill,np.float32);f[d['y']:d['y']+d['h'],d['x']:d['x']+d['w']]=i;return f
PL={}
ED={}   # (v,slot,product)-> dict(object=,dark=,light=) full canvases
def layers(v,s,p):
  o=row(v,s,p);k=(v,s,o['product'])
  if k in ED: return ED[k]
  return {t:full(o[t],255 if t=='dark' else 0) for t in('object','dark','light') if t in o}
def comp(v,ch={},off=(),upto=99,plate=None):
  im=plate.copy() if plate is not None else PL[v].copy() if v in PL else fr(A+MAN['frames'][v]['plate'])
  for s,w in sorted(MAN['frames'][v]['slots'].items(),key=lambda t:t[1]['z']):
    if s in off or w['z']>=upto: continue
    o=row(v,s,ch.get(s,w['default']))
    if o.get('in_plate'): continue
    im=over(im,layers(v,s,o['product']))
  return im
def over(im,L):
  if 'dark' in L: im=im*(L['dark'][...,:3]/255)
  if 'light' in L: im=np.minimum(im/(1-L['light'][...,:3]/255*.9999),255)
  o=L['object'];a=o[...,3:]/255;return im*(1-a)+o[...,:3]*a
def show(n,*c,z=1,cols=None,box=None):
  T=[]
  for i in c:
    if box: i=i[box[1]:box[3],box[0]:box[2]]
    T.append(cv2.resize(np.clip(i,0,255).astype(np.uint8),None,fx=z,fy=z,interpolation=cv2.INTER_CUBIC if z>1 else cv2.INTER_AREA))
  h=max(i.shape[0] for i in T);w=max(i.shape[1] for i in T);T=[cv2.copyMakeBorder(i,0,h-i.shape[0]+4,0,w-i.shape[1]+4,0,value=(255,255,255)) for i in T];k=cols or len(T)
  while len(T)%k: T.append(np.full_like(T[0],255))
  wr(n,np.vstack([np.hstack(T[j:j+k]) for j in range(0,len(T),k)]))
def biggest(m):
  k,l,s,_=cv2.connectedComponentsWithStats(np.uint8(m));return np.uint8(l==1+s[1:,4].argmax()) if k>1 else np.uint8(m)
def fillh(m):
  c,_=cv2.findContours(np.uint8(m),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);k=np.zeros((H,W),np.uint8);cv2.drawContours(k,c,-1,1,-1);return k
EL=lambda n:cv2.getStructuringElement(2,(n,n))
def grow(col,ok,n=12):   # colours of ok pixels carried outward: no neighbour colour is left in the soft edge
  ys,xs=np.where(cv2.dilate(np.uint8(ok),EL(2*n+1))>0);b=(max(0,ys.min()),ys.max()+1,max(0,xs.min()),xs.max()+1);k=np.uint8(ok)[b[0]:b[1],b[2]:b[3]];c=col[b[0]:b[1],b[2]:b[3]]
  _,lb=cv2.distanceTransformWithLabels(1-k,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);py,px=np.where(k>0);mp=np.zeros((lb.max()+1,3),np.float32);mp[lb[py,px]]=c[py,px];q=mp[lb];q=np.where(k[...,None]>0,c,np.dstack([G(q[...,i],1.) for i in range(3)]));o=col.copy();o[b[0]:b[1],b[2]:b[3]]=q;return o
def lum(i): return np.float32(i)@np.float32([.114,.587,.299])
