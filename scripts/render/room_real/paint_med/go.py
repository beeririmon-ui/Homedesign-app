import sys,os,json,base64,hashlib,cv2,fcntl,tempfile,time
import numpy as np
R='/home/user/homedesign-app/';sys.path.insert(0,R+'scripts/render');import gemini_run as g
C71='/tmp/claude-0/s/413234451779/scratchpad/collage71/';S=C71+'paint-med/';L=R+'status/render-ledger.json';LOCK='/tmp/claude-0/s/413234451779/scratchpad/ledger.lock';CAP=2.60
PLAN={c['id']:c for c in json.load(open(R+'assets/prompts/collage-2026-12-31/med.json'))['calls']}
def led(lid,cap=False,**kw):
  "atomic read-modify-write under the shared lock"
  with open(LOCK,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX);d=json.load(open(L));J=d['jobs']
    if cap:
      s=sum(x.get('cost_usd',0) for k,x in J.items() if k.startswith('FB173-med-'))
      if s+kw['cost_usd']>CAP: raise SystemExit(f'CAP: {s:.4f} spent')
      if lid in J: raise SystemExit('exists '+lid)
    J.setdefault(lid,{}).update(kw);J[lid]['updated']=g.now();d['spent_usd']=g.spent(J)
    fd,t=tempfile.mkstemp(dir=os.path.dirname(L),prefix='.ledger-');
    with os.fdopen(fd,'w') as f: f.write(json.dumps(d,ensure_ascii=False,indent=1)+'\n')
    os.chmod(t,0o644);os.replace(t,L);return round(sum(x.get('cost_usd',0) for k,x in J.items() if k.startswith('FB173-med-')),4)
def call(name,imgs,prompt,take=1,size='2K',ar='16:9',note=''):
  lid=f'FB173-med-{name}-{take}';model=g.CFG['models']['nano-banana-2']['id'];pr=g.CFG['prices_usd'][model];usd=round(pr['out'][size]+(1200*len(imgs)+800)*pr['in_per_mtok']/1e6,4);parts=[]
  for i in imgs:
    im=cv2.imread(i) if isinstance(i,str) else i;h,w=im.shape[:2];z=2048/w if w<2048 and not isinstance(i,str) else min(1,2720/max(h,w))
    im=cv2.resize(im,(round(w*z),round(h*z)),interpolation=cv2.INTER_AREA if z<1 else cv2.INTER_CUBIC);parts.append(dict(type='image',mime_type='image/jpeg',data=base64.b64encode(cv2.imencode('.jpg',im,[1,94])[1].tobytes()).decode()))
  P=R+'assets/prompts/fb173-2027-01-01/';os.makedirs(P,exist_ok=True)
  json.dump(dict(id=lid,model=model,size=size,inputs=['the crop of the current picture (see manifest)']+[i.replace(C71,'$HD_C71/') for i in imgs if isinstance(i,str)],prompt=prompt,seed=None,approval='owner 2027-01-01, collage plan FB170'),open(f'{P}med-{name}-{take}.json','w'),indent=1,ensure_ascii=False)
  tot=led(lid,cap=True,state='sending',model=model,cost_usd=usd,attempts=1,started=g.now(),stage='fb173',approval='owner 2027-01-01, FB170',prompt_sha=hashlib.sha256(prompt.encode()).hexdigest()[:16],note=note or f'mediterranean master {name}')
  try: img,_=g.call(model,dict(model=model,input=parts+[dict(type='text',text=prompt)],response_modalities=['image'],response_format=dict(type='image',aspect_ratio=ar,image_size=size)))
  except Exception as e:
    m=getattr(e,'read',lambda:b'')();led(lid,state='failed',cost_usd=0,note=g._redact(str(m[:200])));print('ERR',type(e).__name__,g._redact(str(e)[:200]),g._redact(str(m[:300])));raise SystemExit(1)
  out=f'{S}{name}-{take}.png';open(out,'wb').write(img);led(lid,state='generated',output=f'$HD_SCRATCH/collage71/paint-med/{name}-{take}.png',finished=g.now());print('ok',lid,usd,'total',tot,cv2.imread(out).shape);return out
def back(base,box,gen,out,poly=None,f=22,gainon=True,lim=25):
  b=cv2.imread(base).astype(np.float32);x0,y0,x1,y1=box;w,h=x1-x0,y1-y0;c=b[y0:y1,x0:x1];q=cv2.resize(cv2.imread(gen),(w,h),interpolation=cv2.INTER_AREA).astype(np.float32);m=np.zeros((h,w),np.uint8)
  if poly is not None:
    for p in poly: cv2.fillPoly(m,[np.int32(p)-[x0,y0]],255)
  else: m[(0 if y0==0 else f*2):(h if y1==1530 else h-f*2),(0 if x0==0 else f*2):(w if x1==2720 else w-f*2)]=255
  G=lambda i:cv2.cvtColor(i.clip(0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY);M=np.eye(2,3,dtype=np.float32);om=255-cv2.dilate(m,np.ones((9,9)))
  try:
    cc,M=cv2.findTransformECC(G(c),G(q),M,cv2.MOTION_AFFINE,(3,150,1e-5),om if om.mean()>25 else None,5)
    if np.abs(M-np.eye(2,3)).max()>lim or np.abs(M-np.eye(2,3))[:,:2].max()>.02: M=np.eye(2,3,dtype=np.float32);cc='rejected'
    q=cv2.warpAffine(q,M,(w,h),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
  except cv2.error: cc='fail'
  o=om>0;gain=np.clip((c[o].mean(0)+1)/(q[o].mean(0)+1),.85,1.18) if gainon and o.sum()>500 else np.ones(3);q=q*gain;a=cv2.GaussianBlur(m,(0,0),f/2).astype(np.float32)
  a=a[...,None]/255;b[y0:y1,x0:x1]=c*(1-a)+q*a;cv2.imwrite(out,b.clip(0,255).astype(np.uint8));print(out,'ecc',cc,'M',np.round(M,3).tolist(),'gain',np.round(gain,2),'resid',np.round(np.abs(c-q)[o].mean(),1) if o.any() else '')
def crop(p,b): return cv2.imread(p)[b[1]:b[3],b[0]:b[2]]
CAP0=1.80
def call0(name,imgs,prompt,take=1,ar='16:9',note=''):
  "MB0 calls: own cap, at most two takes of each call"
  J=json.load(open(L))['jobs'];s=sum(v.get('cost_usd',0) for k,v in J.items() if k.startswith('FB173-med-MB0-'))
  if s+.11>CAP0: raise SystemExit(f'CAP MB0: {s:.4f}')
  if take>2: raise SystemExit('two takes at most')
  globals()['CAP']=1.6392+CAP0;r=call('MB0-'+name,imgs,prompt,take,'2K',ar,note or 'mediterranean master MB0 '+name);print('MB0 total',round(s+(.1026 if len(imgs)>1 else .102),4));return r
