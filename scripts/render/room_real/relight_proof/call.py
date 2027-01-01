"""Variant B: one 2K edit of one crop of mb1--v5, the seller cut-outs as clean identity references. python3.12 call.py <zone> <take>
Ledger under flock, prefix FB175-relight-, hard cap $0.60. The key is read from the environment by gemini_run and never printed."""
from rl import *
import base64,hashlib,fcntl,tempfile
sys.path.insert(0,R+'scripts/render');import gemini_run as g
import rl_prompts as prompts
L=R+'status/render-ledger.json';LOCK=SC+'ledger.lock';CAP=.60;PRE='FB175-relight-';P=R+'assets/prompts/fb175-relight-2027-01-01/'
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
def jpg(im,q=95): return dict(type='image',mime_type='image/jpeg',data=base64.b64encode(cv2.imencode('.jpg',im,[1,q])[1].tobytes()).decode())
def ref(n):
  c=cv2.imread(C71+'cut/'+n+'.png',-1);al=c[...,3:].astype(np.float32)/255;im=(c[...,:3]*al+255*(1-al)).astype(np.uint8);s=640/max(im.shape[:2])
  return jpg(cv2.copyMakeBorder(cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA),40,40,40,40,cv2.BORDER_CONSTANT,value=(255,255,255)),92)
zone,take=sys.argv[1:3];Z=prompts.ZONE[zone];prompt=prompts.TEXT[f'{zone}-{take}'];refs=prompts.REFS[zone]
src=cv2.imread(O+'mb1--v5.png');q=Z['crop'];src=prompts.placeholders(src,now_masks(),Z.get('hold',{}));im=src[q[1]:q[3],q[0]:q[2]];cv2.imwrite(f'{W}in-{zone}-{take}.jpg',im,[1,92]);z=2048/im.shape[1];im=cv2.resize(im,(2048,round(im.shape[0]*z)),interpolation=cv2.INTER_CUBIC)
lid=f'{PRE}{zone}-{take}';model=g.CFG['models']['nano-banana-2']['id'];pr=g.CFG['prices_usd'][model];usd=round(pr['out']['2K']+(2000+1300*len(refs))*pr['in_per_mtok']/1e6,4)
os.makedirs(P,exist_ok=True);json.dump(dict(id=lid,model=model,size='2K',aspect='16:9',crop=q,input='mb1--v5.png crop, x%.3f to 2048 wide'%z,placeholders=Z.get('hold',{}),references=[f'$HD_SCRATCH/collage71/cut/{n}.png on white (seller cut-out, identity only)' for n in refs],
  prompt=prompt,seed=None,approval='owner 2027-01-01 (FB173 room budget); FB175 relight proof, cap $0.60'),open(f'{P}{zone}-{take}.json','w'),indent=1,ensure_ascii=False)
tot=led(lid,cap=True,state='sending',model=model,cost_usd=usd,attempts=1,started=g.now(),stage='fb175-relight-proof',approval='owner 2027-01-01, FB173 room budget; FB175 relight proof cap 0.60',prompt_sha=hashlib.sha256(prompt.encode()).hexdigest()[:16],note=f'mediterranean master MB1 relight proof {zone}')
try: out,_=g.call(model,dict(model=model,input=[jpg(im)]+[ref(n) for n in refs]+[dict(type='text',text=prompt)],response_modalities=['image'],response_format=dict(type='image',aspect_ratio='16:9',image_size='2K')))
except Exception as e:
  m=getattr(e,'read',lambda:b'')();led(lid,state='failed',cost_usd=0,note=g._redact(str(m[:200])));print('ERR',type(e).__name__,g._redact(str(e)[:200]),g._redact(str(m[:300])));raise SystemExit(1)
if not out: led(lid,state='failed',cost_usd=0,note='no image in the answer');raise SystemExit('no image')
o=f'{W}b-{zone}-{take}.png';open(o,'wb').write(out);led(lid,state='generated',output=f'$HD_SCRATCH/collage71/paint-med/relight/b-{zone}-{take}.png',finished=g.now());print('ok',lid,usd,'total',tot)
