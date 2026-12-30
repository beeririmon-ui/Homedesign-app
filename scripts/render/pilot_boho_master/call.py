"""One Gemini image edit with ledger rows before and after, a cap for the pilot, and a prompt record.
usage: python3.12 call.py <id> <prompt.txt> <out.png> <in1> [in2 ...] [--ar 16:9]
Inputs are our own renders, plates and studio stills only."""
import sys,os,base64,hashlib,json,fcntl
R='/home/user/homedesign-app/';sys.path.insert(0,R+'scripts/render')
import gemini_run as g,cv2
M='gemini-3.1-flash-image';CAP=2.80;L=R+'status/render-ledger.json';PR=R+'assets/prompts/pilot-boho-master-2026-12-30/'
def led(jid,**k):
    with open('/tmp/claude-0/s/413234451779/scratchpad/pbm/ledger.lock','w') as f:
        fcntl.flock(f,fcntl.LOCK_EX);x=g.Ledger(L)
        if k.get('state')=='sending':
            if jid in x.d['jobs']: sys.exit('exists '+jid)
            sp=sum(j.get('cost_usd',0) for j in x.d['jobs'].values() if j.get('stage')=='pilot-boho-master')
            if sp+k['cost_usd']>CAP: sys.exit(f'cap: spent {sp}')
        x.set(jid,**k)
        return round(sum(j.get('cost_usd',0) for j in x.d['jobs'].values() if j.get('stage')=='pilot-boho-master'),3)
def main():
    a=sys.argv[1:];ar='16:9'
    if '--ar' in a: i=a.index('--ar');ar=a[i+1];del a[i:i+2]
    jid,pf,out,*ins=a;jid='PBM-'+jid;P=open(pf).read().strip();pr=g.CFG['prices_usd'][M]
    usd=round(pr['out']['2K']+4000*pr['in_per_mtok']/1e6,4);parts=[];rec=[]
    for f in ins:
        assert 'sku' not in f,'no supplier photo as input'
        im=cv2.imread(f);b=cv2.imencode('.jpg',im,[1,95])[1].tobytes();parts.append(dict(type='image',mime_type='image/jpeg',data=base64.b64encode(b).decode()))
        rec.append(dict(file=f.replace(R,'').replace('/tmp/claude-0/s/413234451779/scratchpad','$HD_SCRATCH'),size=im.shape[1::-1],sha=hashlib.sha256(b).hexdigest()[:16]))
    json.dump(dict(id=jid,model=M,size='2K',aspect_ratio=ar,seed=None,cost_usd=usd,inputs=rec,prompt=P),open(PR+jid+'.json','w'),indent=1,ensure_ascii=False)
    led(jid,state='sending',model=M,cost_usd=usd,attempts=1,started=g.now(),stage='pilot-boho-master',approval='FB168',prompt_sha=hashlib.sha256(P.encode()).hexdigest()[:16])
    try: img,_=g.call(M,dict(model=M,input=parts+[dict(type='text',text=P)],response_modalities=['image'],response_format=dict(type='image',aspect_ratio=ar,image_size='2K')))
    except Exception as e:
        m=getattr(e,'read',lambda:b'')();led(jid,state='failed',cost_usd=0,note=g._redact(str(m[:200]) or type(e).__name__));sys.exit('ERR '+type(e).__name__+g._redact(str(m[:300])))
    open(out,'wb').write(img);t=led(jid,state='generated',output=out.replace('/tmp/claude-0/s/413234451779/scratchpad','$HD_SCRATCH'),finished=g.now());print('ok',jid,cv2.imread(out).shape,'pilot total',t)
main()
