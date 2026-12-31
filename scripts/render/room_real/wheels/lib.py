"""FB170c: shared helpers. call() locks the ledger; sheet()/cells = large crops, 2x2 on a 4K sheet (each cell keeps the whole neighbourhood of the product)."""
import sys,os,base64,hashlib,json,cv2,fcntl,numpy as np
R='/home/user/homedesign-app/';sys.path[:0]=[R+'scripts/render',R+'scripts/render/room_whole'];import gemini_run as g
S=os.environ.get('FB170C','/tmp/claude-0/s/413234451779/scratchpad/fb170c/');A=R+'assets/renders/room-real-boho-master-2026-12-31/'
W,H=2720,1530;L=R+'status/render-ledger.json';CAP=6.0
def lset(lid,**kw):
  with open(S+'../fix1/ledger.lock','w') as k: fcntl.flock(k,fcntl.LOCK_EX);g.Ledger(L).set(lid,**kw)
def spent(): return sum(v.get('cost_usd',0) for k,v in g.Ledger(L).d['jobs'].items() if k.startswith('FB170c-'))
def enc(i,mx):
  im=cv2.imread(i) if isinstance(i,str) else i;h,w=im.shape[:2];z=min(1,mx/max(h,w))
  if z<1: im=cv2.resize(im,(round(w*z),round(h*z)),interpolation=cv2.INTER_AREA)
  return cv2.imencode('.jpg',im,[1,94])[1].tobytes()
def call(name,imgs,prompt,size='2K',ar='16:9',note='',mx=2752):
  model=g.CFG['models']['nano-banana-2']['id'];pr=g.CFG['prices_usd'][model];usd=round(pr['out'][size]+(1200*len(imgs)+800)*pr['in_per_mtok']/1e6,4);lid='FB170c-'+name
  if g.Ledger(L).d['jobs'].get(lid,{}).get('state') in('generated','sending'): return print('exists',lid)
  if spent()+usd>CAP: return print('HARD STOP',spent())
  parts=[dict(type='image',mime_type='image/jpeg',data=base64.b64encode(enc(i,mx)).decode()) for i in imgs]
  P=R+'assets/prompts/fb170c-2026-12-31/';os.makedirs(P,exist_ok=True);json.dump(dict(id=lid,model=model,size=size,aspect=ar,seed=None,cost_usd=usd,inputs=[os.path.basename(i) for i in imgs],prompt=prompt,approval='FB169, FB170'),open(P+name+'.json','w'),indent=1,ensure_ascii=False)
  row=dict(model=model,cost_usd=usd,attempts=1,stage='fb170',approval='FB169, FB170',prompt_sha=hashlib.sha256(prompt.encode()).hexdigest()[:16],note=note or name);lset(lid,state='sending',started=g.now(),**row)
  try:
    img,_=g.call(model,dict(model=model,input=parts+[dict(type='text',text=prompt)],response_modalities=['image'],response_format=dict(type='image',aspect_ratio=ar,image_size=size)))
    if not img: raise RuntimeError('no image')
  except Exception as e:
    m=getattr(e,'read',lambda:b'')();row['cost_usd']=0;lset(lid,state='failed',**{**row,'note':g._redact(str(m[:200]) or type(e).__name__)});return print('ERR',type(e).__name__,g._redact(str(m[:300])))
  open(S+name+'.png','wb').write(img);lset(lid,state='generated',**row,output='$HD_SCRATCH/fb170c/'+name+'.png',finished=g.now());print('ok',lid,cv2.imread(S+name+'.png').shape,usd,'total',round(spent(),3))
def rd(p): return cv2.imread(p if p.startswith('/') else S+p)
def fr(p): return rd(p).astype(np.float32)
def wr(n,i): cv2.imwrite(n if n.startswith('/') else S+n,i.clip(0,255).round().astype(np.uint8),[1,88] if n.endswith('jpg') else [])
def show(n,*im,z=1,cols=None):
  im=[cv2.resize(i.clip(0,255).astype(np.uint8),None,fx=z,fy=z,interpolation=cv2.INTER_CUBIC) for i in im];h=max(i.shape[0] for i in im);w=max(i.shape[1] for i in im)
  im=[cv2.copyMakeBorder(i,0,h-i.shape[0]+4,0,w-i.shape[1]+4,cv2.BORDER_CONSTANT,value=(255,255,255)) for i in im];c=cols or len(im)
  while len(im)%c: im.append(np.full_like(im[0],255))
  wr(n,np.vstack([np.hstack(im[k:k+c]) for k in range(0,len(im),c)]))
ISNET=S+'isnet.onnx'  # Apache-2.0 isnet-general-use.onnx, rembg release v0.0.0
def isnets(crops):
  import subprocess,uuid
  x=np.stack([(cv2.resize(c.clip(0,255).astype(np.uint8)[...,::-1],(1024,1024),interpolation=cv2.INTER_LINEAR).astype(np.float32)/255-.5).transpose(2,0,1) for c in crops]);k=S+'seg-'+uuid.uuid4().hex[:8];np.save(k+'.npy',x)
  subprocess.run(['python3.13',os.path.dirname(os.path.abspath(__file__))+'/seg13.py',ISNET,k+'.npy',k+'-o.npy'],check=True);p=np.load(k+'-o.npy');os.remove(k+'.npy');os.remove(k+'-o.npy')
  return [cv2.resize((q-q.min())/(q.max()-q.min()+1e-6),c.shape[1::-1],interpolation=cv2.INTER_LINEAR) for q,c in zip(p,crops)]
