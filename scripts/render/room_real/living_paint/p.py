import sys,os,json,base64,hashlib,fcntl,cv2,numpy as np
R='/home/user/homedesign-app/';sys.path.insert(0,R+'scripts/render');import gemini_run as g
C71='/tmp/claude-0/s/413234451779/scratchpad/collage71/';S=C71+'paint-living/';L=R+'status/render-ledger.json';CAP=2.60
STAGE='boho-living-base-2027-01-01';PD=R+'assets/prompts/'+STAGE+'/'
CALLS={c['id']:c for c in json.load(open(R+'assets/prompts/collage-2026-12-31/living.json'))['calls']}
def led(lid=None,cap_add=0,**kw):
  with open('/tmp/claude-0/s/413234451779/scratchpad/ledger.lock','w') as f:
    fcntl.flock(f,fcntl.LOCK_EX)
    d=json.load(open(L));mine=sum(j.get('cost_usd',0) for j in d['jobs'].values() if j.get('stage')==STAGE)
    if lid:
      if cap_add and mine+cap_add>CAP: raise SystemExit(f'CAP {mine}+{cap_add}')
      if cap_add and lid in d['jobs']: raise SystemExit('exists '+lid)
      e=d['jobs'].setdefault(lid,{});e.update(kw);e['updated']=g.now();d['spent_usd']=g.spent(d['jobs'])
      t=L+'.tmp-living';json.dump(d,open(t,'w'),ensure_ascii=False,indent=1);open(t,'a').write('\n');os.replace(t,L)
    return round(mine+cap_add,4)
def call(name,imgs,prompt,size='2K',ar='16:9'):
  model='gemini-3.1-flash-image';pr=g.CFG['prices_usd'][model];usd=round(pr['out'][size]+(1200*len(imgs)+800)*pr['in_per_mtok']/1e6,4);lid='BL27-'+name
  parts=[]
  for i in imgs:
    im=cv2.imread(i);h,w=im.shape[:2];z=min(1,2720/max(h,w));im=cv2.resize(im,(int(w*z),int(h*z)),interpolation=cv2.INTER_AREA)
    parts.append(dict(type='image',mime_type='image/jpeg',data=base64.b64encode(cv2.imencode('.jpg',im,[1,95])[1].tobytes()).decode()))
  os.makedirs(PD,exist_ok=True);json.dump(dict(id=lid,model=model,size=size,aspect=ar,inputs=['$HD_C71/'+os.path.relpath(i,C71) for i in imgs],prompt=prompt,approval='owner 2027-01-01',cost_usd=usd),open(PD+name+'.json','w'),indent=1,ensure_ascii=False)
  tot=led(lid,usd,state='sending',model=model,cost_usd=usd,attempts=1,started=g.now(),stage=STAGE,approval='owner 2027-01-01',prompt_sha=hashlib.sha256(prompt.encode()).hexdigest()[:16],note='boho living M0-B '+name)
  try: img,_=g.call(model,dict(model=model,input=parts+[dict(type='text',text=prompt)],response_modalities=['image'],response_format=dict(type='image',aspect_ratio=ar,image_size=size)))
  except Exception as e:
    m=getattr(e,'read',lambda:b'')();led(lid,state='failed',cost_usd=0,note=g._redact(str(m[:200])));raise SystemExit('ERR '+type(e).__name__+g._redact(str(m[:300])))
  open(S+name+'.png','wb').write(img);led(lid,state='generated',output='$HD_SCRATCH/collage71/paint-living/'+name+'.png',finished=g.now());print('ok',lid,usd,'total',tot)
def item(cid,cur,tag='1',prompt=None,box=None,up=True,refs=None):
  c=CALLS[cid];x0,y0,x1,y1=box or c['crop'];im=cv2.imread(S+cur)[y0:y1,x0:x1]
  if x1-x0<1376: im=cv2.resize(im,None,fx=1376/(x1-x0),fy=1376/(x1-x0),interpolation=cv2.INTER_CUBIC)
  n=f'{cid}-{tag}';cv2.imwrite(S+n+'-in.png',im)
  call(n,[S+n+'-in.png']+(refs if refs is not None else [C71+r for r in c['refs']]),prompt or c['prompt'])
def back(cur,box,gen,out,polys=None,f=30,ecc_all=False):
  b=cv2.imread(S+cur).astype(np.float32);x0,y0,x1,y1=box;w,h=x1-x0,y1-y0;c=b[y0:y1,x0:x1];gi=cv2.imread(S+gen);G0=cv2.resize(gi,(w,h),interpolation=cv2.INTER_AREA).astype(np.float32);q=G0
  m=np.zeros((h,w),np.uint8)
  if polys:
    for p in polys: cv2.fillPoly(m,[np.int32(p)-[x0,y0]],255)
  else: m[f*2 if y0 else 0:h-f*2 if y1<1530 else h,f*2 if x0 else 0:w-f*2 if x1<2720 else w]=255
  gr=lambda i:cv2.cvtColor(i.clip(0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY)
  om=255-cv2.dilate(m,np.ones((9,9)));o=om>0
  M=np.eye(2,3,dtype=np.float32)
  try:
    cc,M=cv2.findTransformECC(gr(c),gr(q),M,cv2.MOTION_AFFINE,(3,150,1e-6),om if (not ecc_all and om.mean()>60) else None,5)
    if np.abs(M-np.eye(2,3)).max()>25: M=np.eye(2,3,dtype=np.float32);cc='rej'
    q=cv2.warpAffine(q,M,(w,h),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
  except cv2.error: cc='fail'
  ring=(cv2.dilate(m,np.ones((61,61)))>0)&o
  gain=np.clip((c[ring].mean(0)+1)/(q[ring].mean(0)+1),.82,1.18) if ring.sum()>500 else np.ones(3)
  q=q*gain;a=cv2.GaussianBlur(m,(0,0),f/2).astype(np.float32)[...,None]/255
  if y0==0 or x0==0 or x1==2720: pass
  b[y0:y1,x0:x1]=c*(1-a)+q*a;cv2.imwrite(S+out,b.clip(0,255).astype(np.uint8));print(out,'ecc',cc,'M',np.round(M,3).tolist(),'gain',np.round(gain,2))
def see(f,box,out='v.jpg',w=1600):
  i=cv2.imread(S+f);x0,y0,x1,y1=box;i=i[y0:y1,x0:x1];z=w/i.shape[1];cv2.imwrite(S+out,cv2.resize(i,None,fx=z,fy=z,interpolation=cv2.INTER_CUBIC if z>1 else cv2.INTER_AREA),[1,90])
NL=lambda s:s.replace('; the lamps are on, low','').replace('nothing added','no lamp and no other object added')
def PR(s):
  s=NL(s).replace('a narrow dark contact line and a soft shadow that follows the light','resting with its real weight: a soft shadow on the surface, darkest right where it touches and fading away from the window (to the right), never a drawn black line')
  return s
LT="Light: October afternoon: warm sun through the balcony doors at the left, reed stripes and leaf shadows on the wall and the cushions; the lamps are on, low."
def PX(cid,light,extra=''):
  c=CALLS[cid]['prompt'];assert LT in c
  return PR(c.replace(LT,'Light: '+light)).replace('no lamp and no other object','no other object')+' '+extra
