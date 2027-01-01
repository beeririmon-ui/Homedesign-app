"""FB174 shadow proof, mediterranean master (2027-01-01). Shared paths, the ledger, the model call, the return to the frame."""
import sys,os,json,base64,hashlib,fcntl,tempfile,cv2
import numpy as np
R='/home/user/homedesign-app/';sys.path.insert(0,R+'scripts/render');sys.path.insert(0,R+'scripts/render/room_real')
import gemini_run as g, geo2
SC='/tmp/claude-0/s/413234451779/scratchpad/';C71=SC+'collage71/';S=C71+'paint-med/shadow/';O=R+'assets/renders/room-real-med-master-2027-01-01/'
L=R+'status/render-ledger.json';LOCK=SC+'ledger.lock';CAP=.70;PRE=os.environ.get('SP_PRE','FB174-shadow-');   # round 2: SP_PRE=FB174-r2- (its own cap)
P=R+'assets/prompts/fb174-shadow-2027-01-01/'
SUN=np.array([1,-.25,-.7]);SUN=SUN/np.linalg.norm(SUN)
ZONE=dict(mag=[1900,1069,2720,1530],sconces=[1050,380,2350,1111],sill0=[0,470,1000,1032],rightw=[1080,420,2290,1101],shelf=[900,250,2000,869],right=[1380,520,2280,1026],left=[380,480,1280,986])
def led(lid,cap=False,**kw):
  with open(LOCK,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX);d=json.load(open(L));J=d['jobs'];s=sum(x.get('cost_usd',0) for k,x in J.items() if k.startswith(PRE))
    if cap:
      if s+kw['cost_usd']>CAP: raise SystemExit(f'CAP: {s:.4f} spent')
      if lid in J: raise SystemExit('exists '+lid)
    J.setdefault(lid,{}).update(kw);J[lid]['updated']=g.now();d['spent_usd']=g.spent(J)
    fd,t=tempfile.mkstemp(dir=os.path.dirname(L),prefix='.ledger-')
    with os.fdopen(fd,'w') as f: f.write(json.dumps(d,ensure_ascii=False,indent=1)+'\n')
    os.chmod(t,0o644);os.replace(t,L);return round(sum(x.get('cost_usd',0) for k,x in J.items() if k.startswith(PRE)),4)
def call(zone,take,img,prompt,note=''):
  "one 2K edit of one crop; at most two takes of a zone plus one alternative ('alt')"
  lid=f'{PRE}{zone}-{take}';model=g.CFG['models']['nano-banana-2']['id'];pr=g.CFG['prices_usd'][model];usd=round(pr['out']['2K']+2000*pr['in_per_mtok']/1e6,4)
  h,w=img.shape[:2];z=2048/w;im=cv2.resize(img,(2048,round(h*z)),interpolation=cv2.INTER_CUBIC)
  part=dict(type='image',mime_type='image/jpeg',data=base64.b64encode(cv2.imencode('.jpg',im,[1,95])[1].tobytes()).decode())
  os.makedirs(P,exist_ok=True);json.dump(dict(id=lid,model=model,size='2K',aspect='16:9',crop=ZONE[zone],input='sill0: mb0-planar (mb0--v3 with the planar shadows of MB1 carried over, mb0.py); other zones: mb1--v2.png with the old shadows removed in code (clean.py)',prompt=prompt,seed=None,approval='owner 2027-01-01 (FB173 room budget), FB174 proof, cap $0.70',note=note),open(f'{P}{zone}-{take}.json','w'),indent=1,ensure_ascii=False)
  tot=led(lid,cap=True,state='sending',model=model,cost_usd=usd,attempts=1,started=g.now(),stage='fb174-shadow-proof',approval='owner 2027-01-01, FB173 room budget; FB174 proof cap 0.70',prompt_sha=hashlib.sha256(prompt.encode()).hexdigest()[:16],note=note or f'mediterranean master shadow proof {zone}')
  try: out,_=g.call(model,dict(model=model,input=[part,dict(type='text',text=prompt)],response_modalities=['image'],response_format=dict(type='image',aspect_ratio='16:9',image_size='2K')))
  except Exception as e:
    m=getattr(e,'read',lambda:b'')();led(lid,state='failed',cost_usd=0,note=g._redact(str(m[:200])));print('ERR',type(e).__name__,g._redact(str(e)[:200]),g._redact(str(m[:300])));raise SystemExit(1)
  o=f'{S}{zone}-{take}.png';open(o,'wb').write(out);led(lid,state='generated',output=f'$HD_SCRATCH/collage71/paint-med/shadow/{zone}-{take}.png',finished=g.now());print('ok',lid,usd,'total',tot);return o
