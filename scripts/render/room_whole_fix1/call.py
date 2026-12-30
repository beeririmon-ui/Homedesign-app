"""One Gemini image call with ledger rows before and after, a cap for the round, and a prompt record.
usage: python3.12 call.py <id> <prompt.txt> <out.png> [in1 in2 ...] [--ar 1:1] [--size 1K]
Inputs are our own renders, plates and studio stills only; none for a studio still (text only)."""
import sys,os,base64,hashlib,json,fcntl
R='/home/user/homedesign-app/';sys.path.insert(0,R+'scripts/render')
import gemini_run as g,cv2
H='/tmp/claude-0/s/413234451779/scratchpad'
M='gemini-3.1-flash-image';CAP=4.45;ST='room-whole-fix1';L=R+'status/render-ledger.json';PR=R+'assets/prompts/room-whole-fix1-2026-12-30/'
def led(jid,**k):
    with open(H+'/pbm/ledger.lock','w') as f:      # the lock file the parallel render agents share
        fcntl.flock(f,fcntl.LOCK_EX);x=g.Ledger(L)
        sm=lambda:round(sum(j.get('cost_usd',0) for j in x.d['jobs'].values() if j.get('stage')==ST),3)
        if k.get('state')=='sending':
            if jid in x.d['jobs']: sys.exit('exists '+jid)
            if sm()+k['cost_usd']>CAP: sys.exit(f'cap: spent {sm()}')
        x.set(jid,**k);return sm()
def main():
    a=sys.argv[1:];o={'--ar':'1:1','--size':'1K'}
    for k in o:
        if k in a: i=a.index(k);o[k]=a[i+1];del a[i:i+2]
    jid,pf,out,*ins=a;jid='RWF1-'+jid;P=open(pf).read().strip();pr=g.CFG['prices_usd'][M];ar,sz=o['--ar'],o['--size']
    usd=round(pr['out'][sz]+(1120*len(ins)+900)*pr['in_per_mtok']/1e6,4);parts=[];rec=[]
    for f in ins:
        assert 'sku' not in f,'no supplier photo as input'
        im=cv2.imread(f);b=cv2.imencode('.jpg',im,[1,95])[1].tobytes();parts.append(dict(type='image',mime_type='image/jpeg',data=base64.b64encode(b).decode()))
        rec.append(dict(file=f.replace(R,'').replace(H,'$HD_SCRATCH'),size=im.shape[1::-1],sha=hashlib.sha256(b).hexdigest()[:16]))
    json.dump(dict(id=jid,model=M,size=sz,aspect_ratio=ar,seed=None,cost_usd=usd,inputs=rec or 'none (text only)',prompt=P),open(PR+jid+'.json','w'),indent=1,ensure_ascii=False)
    led(jid,state='sending',model=M,cost_usd=usd,attempts=1,started=g.now(),stage=ST,approval='FB169, FB153',prompt_sha=hashlib.sha256(P.encode()).hexdigest()[:16])
    try: img,_=g.call(M,dict(model=M,input=parts+[dict(type='text',text=P)],response_modalities=['image'],response_format=dict(type='image',aspect_ratio=ar,image_size=sz)))
    except Exception as e:
        m=getattr(e,'read',lambda:b'')();led(jid,state='failed',cost_usd=0,note=g._redact(str(m[:200]) or type(e).__name__));sys.exit('ERR '+type(e).__name__+g._redact(str(m[:300])))
    open(out,'wb').write(img);t=led(jid,state='generated',output=out.replace(H,'$HD_SCRATCH'),finished=g.now());print('ok',jid,cv2.imread(out).shape,'round total',t)
main()
