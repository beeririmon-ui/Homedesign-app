"""room_whole/call.py: one Gemini image edit, with a ledger row before and after, a spend cap and a prompt record.
usage: python3.12 call.py --stage S --approval A --cap USD [--size 2K|4K] [--ar 16:9] <id> <prompt.txt> <out.png> <in1> [in2 ...]
Inputs are our own renders, plates, collages and studio stills only (a path with 'sku' or 'sup/' is refused). The key comes from the environment."""
import sys,os,base64,hashlib,json,fcntl,argparse
R=os.path.abspath(os.path.join(os.path.dirname(__file__),'../../..'))+'/';sys.path.insert(0,R+'scripts/render')
import gemini_run as g,cv2
L=R+'status/render-ledger.json';SC=os.environ.get('HD_SCRATCH','/tmp/claude-0/s/413234451779/scratchpad')
# the same lock file as the pilot and the parallel agents
LOCK=SC+'/pbm/ledger.lock'
def total(x,stage): return round(sum(j.get('cost_usd',0) for j in x.d['jobs'].values() if j.get('stage')==stage),4)
def led(a,**k):
    with open(LOCK,'a') as f:
        fcntl.flock(f,fcntl.LOCK_EX);x=g.Ledger(L)
        if k.get('state')=='sending':
            if a.id in x.d['jobs']: sys.exit('exists '+a.id)
            if total(x,a.stage)+k['cost_usd']>a.cap: sys.exit(f'cap: spent {total(x,a.stage)}')
        x.set(a.id,**k);return total(x,a.stage)
def main():
    p=argparse.ArgumentParser();p.add_argument('--stage',required=True);p.add_argument('--approval',required=True);p.add_argument('--cap',type=float,required=True)
    p.add_argument('--size',default='2K');p.add_argument('--ar',default='16:9');p.add_argument('--model',default='gemini-3.1-flash-image');p.add_argument('--prompts',required=True)
    p.add_argument('id');p.add_argument('prompt');p.add_argument('out');p.add_argument('ins',nargs='+');a=p.parse_args()
    P=open(a.prompt).read().strip();pr=g.CFG['prices_usd'][a.model];usd=round(pr['out'][a.size]+(len(a.ins)*1120+900)*pr['in_per_mtok']/1e6,4);parts=[];rec=[]
    for f in a.ins:
        assert 'sku' not in f and '/sup/' not in f,'no supplier photo as input'
        im=cv2.imread(f);b=cv2.imencode('.jpg',im,[1,95])[1].tobytes();parts.append(dict(type='image',mime_type='image/jpeg',data=base64.b64encode(b).decode()))
        rec.append(dict(file=f.replace(R,'').replace(SC,'$HD_SCRATCH'),size=im.shape[1::-1],sha=hashlib.sha256(b).hexdigest()[:16]))
    os.makedirs(a.prompts,exist_ok=True);json.dump(dict(id=a.id,model=a.model,size=a.size,aspect_ratio=a.ar,seed=None,cost_usd=usd,inputs=rec,prompt=P),open(f'{a.prompts}/{a.id}.json','w'),indent=1,ensure_ascii=False)
    led(a,state='sending',model=a.model,cost_usd=usd,attempts=1,started=g.now(),stage=a.stage,approval=a.approval,prompt_sha=hashlib.sha256(P.encode()).hexdigest()[:16])
    try:
        img,_=g.call(a.model,dict(model=a.model,input=parts+[dict(type='text',text=P)],response_modalities=['image'],response_format=dict(type='image',aspect_ratio=a.ar,image_size=a.size)))
        if not img: raise RuntimeError('no image')
    except Exception as e:
        m=getattr(e,'read',lambda:b'')();led(a,state='failed',cost_usd=0,note=g._redact(str(m[:200]) or type(e).__name__));sys.exit('ERR '+type(e).__name__+g._redact(str(m[:300])))
    open(a.out,'wb').write(img);t=led(a,state='generated',output=a.out.replace(SC,'$HD_SCRATCH'),finished=g.now());print('ok',a.id,cv2.imread(a.out).shape,'usd',usd,'stage total',t)
main()
