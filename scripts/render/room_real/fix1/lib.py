import sys,os,base64,hashlib,json,cv2,math,numpy as np
R='/home/user/homedesign-app/';sys.path.insert(0,R+'scripts/render');import gemini_run as g
S=os.environ.get('FIX1','/tmp/claude-0/s/413234451779/scratchpad/fix1/')
SRC=R+'assets/renders/room-real-boho-master-2026-12-31/'
W,H=2720,1530;F=24/36*W;Y=17.66
C={'mb0':((-.7,21.05,1.05),0,.5,.46),'mb1':((1.6,21.2,1.05),33.7,.5,.418)}
def P(c,p):
  (x,y,z),t,u0,v0=C[c];t=math.radians(t);d=np.array(p,float)-[x,y,z];f=d@[-math.sin(t),-math.cos(t),0];r=d@[math.cos(t),-math.sin(t),0]
  return (u0*W+F*r/f, v0*H-F*d[2]/f)
def inv(c,u,v,plane,val):
  """image point -> room point on x=val, y=val or z=val"""
  (x,y,z),t,u0,v0=C[c];t=math.radians(t);a=(u-u0*W)/F;b=-(v-v0*H)/F
  d=np.array([-math.sin(t)+a*math.cos(t),-math.cos(t)-a*math.sin(t),b]);o=np.array([x,y,z]);k='xyz'.index(plane);return o+d*(val-o[k])/d[k]
import fcntl
def lset(L,lid,**kw):
  with open(S+'ledger.lock','w') as k: fcntl.flock(k,fcntl.LOCK_EX);g.Ledger(L).set(lid,**kw)
def call(name,imgs,prompt,mk='nano-banana-2',size='2K',ar='16:9',note=''):
  model=g.CFG['models'][mk]['id'];pr=g.CFG['prices_usd'][model];usd=round(pr['out'][size]+(1200*len(imgs)+800)*pr['in_per_mtok']/1e6,4);lid='FB170b-'+name;L=R+'status/render-ledger.json'
  jobs=g.Ledger(L).d['jobs']
  if jobs.get(lid,{}).get('state')=='generated': return print('exists',lid)
  tot=sum(v.get('cost_usd',0) for k,v in jobs.items() if k.startswith('FB170b-'))
  if tot+usd>3: return print('HARD STOP',tot)
  parts=[]
  for i in imgs:
    im=cv2.imread(i);h,w=im.shape[:2];z=min(1,2720/max(h,w));im=cv2.resize(im,(int(w*z),int(h*z)),interpolation=cv2.INTER_AREA)
    parts.append(dict(type='image',mime_type='image/jpeg',data=base64.b64encode(cv2.imencode('.jpg',im,[1,94])[1].tobytes()).decode()))
  D=R+'assets/prompts/fb170b-2026-12-31/';os.makedirs(D,exist_ok=True);json.dump(dict(id=lid,model=model,size=size,aspect=ar,inputs=[os.path.relpath(i,S) for i in imgs],prompt=prompt,approval='FB170'),open(D+name+'.json','w'),indent=1,ensure_ascii=False)
  lset(L,lid,state='sending',model=model,cost_usd=usd,attempts=1,started=g.now(),stage='fb170',approval='FB170',prompt_sha=hashlib.sha256(prompt.encode()).hexdigest()[:16],note=note or name)
  row=dict(model=model,cost_usd=usd,attempts=1,stage='fb170',approval='FB170',prompt_sha=hashlib.sha256(prompt.encode()).hexdigest()[:16],note=note or name)
  try: img,_=g.call(model,dict(model=model,input=parts+[dict(type='text',text=prompt)],response_modalities=['image'],response_format=dict(type='image',aspect_ratio=ar,image_size=size)))
  except Exception as e:
    m=getattr(e,'read',lambda:b'')();lset(L,lid,state='failed',cost_usd=0,note=g._redact(str(m[:200])));return print('ERR',type(e).__name__,g._redact(str(m[:300])))
  open(S+name+'.png','wb').write(img);lset(L,lid,state='generated',**row,output='$HD_SCRATCH/fix1/'+name+'.png',finished=g.now());print('ok',lid,usd,'total',round(tot+usd,3))
def crop(src,box,name): cv2.imwrite(S+name,cv2.imread(S+src)[box[1]:box[3],box[0]:box[2]]);return S+name
def back(base,box,gen,out,poly=None,f=22,gainlim=.18,align=None):
  """blend a redraw back: ECC outside the polygon, per-channel gain, soft seam"""
  b=cv2.imread(S+base).astype(np.float32);x0,y0,x1,y1=box;w,h=x1-x0,y1-y0;c=b[y0:y1,x0:x1];q=cv2.resize(cv2.imread(S+gen),(w,h),interpolation=cv2.INTER_AREA).astype(np.float32)
  m=np.zeros((h,w),np.uint8)
  if poly is not None:
    for p in (poly if isinstance(poly[0][0],(tuple,list)) else [poly]): cv2.fillPoly(m,[np.int32(p)-[x0,y0]],255)
  else: m[f*2:-f*2,f*2:-f*2]=255
  G=lambda i:cv2.cvtColor(i.clip(0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY)
  M=np.eye(2,3,dtype=np.float32);om=255-cv2.dilate(m,np.ones((9,9)))
  try:
    cc,M=cv2.findTransformECC(G(c),G(q),M,cv2.MOTION_AFFINE,(3,120,1e-5),om if om.mean()>25 else None,5)
    if np.abs(M-np.eye(2,3)).max()>25: M=np.eye(2,3,dtype=np.float32);cc='rejected'
    q=cv2.warpAffine(q,M,(w,h),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REFLECT_101)
  except cv2.error: cc='fail'
  ring=(cv2.dilate(m,np.ones((61,61)))>0)&(om>0);gain=np.clip((c[ring].mean(0)+1)/(q[ring].mean(0)+1),1-gainlim,1+gainlim) if ring.sum()>500 else 1
  q=q*gain;a=cv2.GaussianBlur(m,(0,0),f/2).astype(np.float32)[...,None]/255
  b[y0:y1,x0:x1]=c*(1-a)+q*a;cv2.imwrite(S+out,b.clip(0,255).astype(np.uint8));print(out,'ecc',cc,'shift',np.round(M[:,2],1),'gain',np.round(gain,2))
def edges(name,m=9,n=44):
  """a whole-picture redraw is 0.8% shallower than the frame: stretch the last rows instead of mirroring them"""
  i=cv2.imread(S+name);y=np.arange(H,dtype=np.float32);s=np.where(y<n,n-(n-y)*(n-m)/n,np.where(y>H-1-n,H-1-n+(y-(H-1-n))*(n-m)/n,y)).astype(np.float32)
  cv2.imwrite(S+name,cv2.remap(i,np.tile(np.arange(W,dtype=np.float32),(H,1)),np.tile(s[:,None],(1,W)),cv2.INTER_CUBIC))
