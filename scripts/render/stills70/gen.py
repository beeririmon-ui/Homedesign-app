"""gen.py <key> [take] [--live]: one studio still from the seller's own photos of the SKU (FB170) and a written description.
Specs in specs.json; the photos are in the scratch only. Ledger row before the call, cap 1.50 USD for the stage."""
import sys,os,json,base64,hashlib,cv2,fcntl
R=os.path.abspath(os.path.join(os.path.dirname(__file__),'../../..'))+'/';sys.path.insert(0,R+'scripts/render')
import gemini_run as g
W=os.environ.get('W70','/tmp/claude-0/s/413234451779/scratchpad/stills70/');L=R+'status/render-ledger.json';PR=R+'assets/prompts/stills-2026-12-31/';CAP=1.50;ST='stills-2026-12-31'
SP=json.load(open(os.path.dirname(os.path.abspath(__file__))+'/specs.json'))
def main():
    a=[x for x in sys.argv[1:] if x!='--live'];k=a[0];t=a[1] if len(a)>1 else '1';s=SP['items'][k];v=s.get('takes',{}).get(t,{})
    P=' '.join([SP['lead'],v.get('what',s['what']),SP['back'],SP['cam'][v.get('cam',s['cam'])],s.get('extra',''),v.get('fix',''),SP['tail']]).strip();assert all(ord(c)<128 for c in P)
    lid=f'ST70-{k}-{t}';M=g.CFG['models']['nano-banana-2']['id'];pr=g.CFG['prices_usd'][M];ims=v.get('inputs',s['inputs'])
    parts=[];rec=[]
    for f,b in ims:
        im=cv2.imread(W+'sku/'+f if not f.startswith('raw/') else W+f);h,w=im.shape[:2];im=im[int(b[1]*h):int(b[3]*h),int(b[0]*w):int(b[2]*w)]
        z=1024/max(im.shape[:2]);im=cv2.resize(im,None,fx=z,fy=z,interpolation=cv2.INTER_AREA if z<1 else cv2.INTER_CUBIC);d=cv2.imencode('.jpg',im,[1,94])[1].tobytes()
        cv2.imwrite(W+f'look/in-{k}-{len(rec)}.jpg',im);parts.append(dict(type='image',mime_type='image/jpeg',data=base64.b64encode(d).decode()));rec.append(dict(photo=f,crop=b,sha=hashlib.sha256(d).hexdigest()[:16]))
    usd=round(pr['out']['1K']+(1120*len(parts)+900)*pr['in_per_mtok']/1e6,4)
    if '--live' not in sys.argv: print(lid,usd,len(P),rec);return
    with open(W+'lock','w') as lk:
        fcntl.flock(lk,fcntl.LOCK_EX);x=g.Ledger(L)
        if lid in x.d['jobs'] and x.d['jobs'][lid].get('state')!='failed': sys.exit('exists '+lid)
        sp=sum(j.get('cost_usd',0) for j in x.d['jobs'].values() if j.get('stage')==ST)
        if sp+usd>CAP: sys.exit(f'cap {sp}')
        os.makedirs(PR,exist_ok=True);json.dump(dict(id=lid,model=M,image_size='1K',aspect_ratio='1:1',seed='not seedable',cost_usd=usd,product=s['product'],sku=s['sku'],inputs=rec,inputs_note='crops of the seller photos of this SKU, by order of images.urls of the card; scratch only, not in the repo',prompt=P,approval='FB170'),open(PR+lid+'.json','w'),indent=1)
        x.set(lid,state='sending',model=M,cost_usd=usd,attempts=1,started=g.now(),stage=ST,approval='FB170',prompt_sha=hashlib.sha256(P.encode()).hexdigest()[:16],note='studio still '+s['product'])
    try: img,_=g.call(M,dict(model=M,input=parts+[dict(type='text',text=P)],response_modalities=['image'],response_format=dict(type='image',aspect_ratio='1:1',image_size='1K')))
    except Exception as e:
        m=getattr(e,'read',lambda:b'')()
        with open(W+'lock','w') as lk: fcntl.flock(lk,fcntl.LOCK_EX);g.Ledger(L).set(lid,state='failed',cost_usd=0,note=g._redact(str(m[:200]) or type(e).__name__))
        sys.exit('ERR '+type(e).__name__+g._redact(str(m[:300])))
    open(W+f'raw/{k}-{t}.png','wb').write(img)
    with open(W+'lock','w') as lk: fcntl.flock(lk,fcntl.LOCK_EX);g.Ledger(L).set(lid,state='generated',output=f'$HD_SCRATCH/stills70/raw/{k}-{t}.png',finished=g.now())
    print('ok',lid,usd)
main()
