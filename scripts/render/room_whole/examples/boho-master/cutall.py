import sys;sys.path.insert(0,'/home/user/homedesign-app/scripts/render/room_whole');sys.path.insert(0,'.')
from refs import *;import atlas as A,os,pickle
a_,b_='mb0','mb1';S='/tmp/claude-0/s/413234451779/scratchpad/'
PL={f:load(f'{f}-plate.png') for f in(a_,b_)};E1W={f:load(f'{f}-e1w.png') for f in(a_,b_)};P={f:load(f+'.png') for f in(a_,b_)}
RES={}
def cell(sheet,i,base,ex=None):
    """cell i of a sheet back on the canvas over base, registered and toned to base -> (box, crop)"""
    j=json.load(open(f'in-{sheet}.json'));b=j['cells'][i][1]
    if sheet not in RES: RES[sheet]=cv2.imread(f'r-s{sheet}.png' if sheet!='fix' else 'r-fix-t1.png')
    c=A.back(RES[sheet],base.clip(0,255).astype(np.uint8),i,b,j['cols'],j['rows']).astype(np.float32);b=tuple(b)
    e=fit(base,c,b,ex,m=0,thr=26,verbose=f'{sheet}{i}');o=base.copy();o[b[1]:b[3],b[0]:b[2]]=e;return b,o
B=json.load(open('fixB.json'));json.dump(dict(cols=3,rows=2,cells=[('fix',b) for b in B]),open('in-fix.json','w'))
OUT={}
def item(f,slot,opt,C,Bg,seeds,box,how='isnet',fade=60,prior=None,z=0,skip=None,band=9,rl=None,poly=None,rgain=1,recol=None,thr=16,line=(),rb=None,one=False,key=False,am=None,**kw):
    """seeds: list of canvas boxes (a pair of lamps = two); box = canvas area of the relight"""
    x0,y0,x1,y1=box;c=C[y0:y1,x0:x1];b=Bg[y0:y1,x0:x1];a=np.zeros(c.shape[:2],np.float32)
    for s in seeds: a=np.maximum(a,seed_mask(c,b,(s[0]-x0,s[1]-y0,s[2]-x0,s[3]-y0),how,None if prior is None else prior[y0:y1,x0:x1],band=band,thr=thr,**kw))
    for q in line:   # hanging cords: the difference to the empty wall is the cord
        d=np.abs(cv2.GaussianBlur(c,(0,0),.6)-cv2.GaussianBlur(b,(0,0),3)).max(2);t=np.zeros_like(a);t[q[1]-y0:q[3]-y0,q[0]-x0:q[2]-x0]=1;a=np.maximum(a,np.clip((d-16)/26,0,1)*t)
    if am is not None: a=am[y0:y1,x0:x1].copy()
    if poly is not None:
        m=np.zeros((H,W),np.uint8);cv2.fillPoly(m,[np.int32(poly)],1);a*=cv2.GaussianBlur(m.astype(np.float32),(0,0),1)[y0:y1,x0:x1]
    if one:
        n,l,st,_=cv2.connectedComponentsWithStats((a>.5).astype(np.uint8));k=1+st[1:,4].argmax();a=a*(cv2.dilate((l==k).astype(np.uint8),np.ones((5,5))))
    if key:   # blue key: what is still blue near the edge belongs to the keyed cloth
        L=cv2.cvtColor((cv2.GaussianBlur(c,(0,0),.7).clip(0,255)/255).astype(np.float32),cv2.COLOR_BGR2Lab);e=cv2.erode((a>.5).astype(np.uint8),np.ones((25,25)))==0;q=cv2.erode(np.clip((L[...,2]-1)/5,0,1),np.ones((3,3)));a=np.where(e,a*q,a)
    r=relight(c,b if rb is None else rb[y0:y1,x0:x1],a,fade,box,skip=None if skip is None else skip[y0:y1,x0:x1],gain=rgain,**(rl or {}));o=np.dstack([spill(c,a).clip(0,255),a*255]).round().astype(np.uint8);o[a==0]=0
    if recol: o[...,:3]=recol(o[...,:3].astype(np.float32)).clip(0,255).astype(np.uint8)
    D,L=pair(r);OUT[f,slot,opt]=dict(box=box,obj=o,dark=D,light=L if L.max()>1 else None,z=z);return a
def merge(f,slot,opt,parts):
    """two half-items (left and right lamp) become one layer"""
    q=[OUT.pop((f,slot,p)) for p in parts];x0=min(p['box'][0] for p in q);y0=min(p['box'][1] for p in q);x1=max(p['box'][2] for p in q);y1=max(p['box'][3] for p in q)
    o=np.zeros((y1-y0,x1-x0,4),np.uint8);d=np.full((y1-y0,x1-x0,3),255,np.uint8);l=np.zeros_like(d)
    for p in q:
        X,Y=p['box'][0]-x0,p['box'][1]-y0;h,w=p['obj'].shape[:2];s=(slice(Y,Y+h),slice(X,X+w));o[s]=np.where(p['obj'][...,3:]>0,p['obj'],o[s]);d[s]=np.minimum(d[s],p['dark'])
        if p['light'] is not None:l[s]=np.maximum(l[s],p['light'])
    OUT[f,slot,opt]=dict(box=(x0,y0,x1,y1),obj=o,dark=d,light=l if l.max()>1 else None,z=q[0]['z'])
def patch(f,slot,opt,C,box,poly,feather=6,z=0):
    x0,y0,x1,y1=box;m=np.zeros((H,W),np.uint8);cv2.fillPoly(m,[np.int32(poly)],255);a=cv2.GaussianBlur(m,(0,0),feather/2)[y0:y1,x0:x1]
    o=np.dstack([C[y0:y1,x0:x1].clip(0,255),a]).round().astype(np.uint8);o[a==0]=0;OUT[f,slot,opt]=dict(box=box,obj=o,dark=None,light=None,z=z)
