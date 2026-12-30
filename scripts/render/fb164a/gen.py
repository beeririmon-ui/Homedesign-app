"""gen.py: one paid call of the FB164 batch A (nano-banana-2 through the Gemini API), ledger + prompt record. Inputs are our own pictures only: a crop of our frame with our clay in it, and our own still. No supplier picture is ever sent.
Stops at CAP_USD of this batch (approval FB153, FB164: target 6, stop at 8)."""
import sys,os,json,hashlib,time,fcntl,urllib.error
R='/home/user/homedesign-app/'; sys.path.insert(0,R+'scripts/render')
import gemini_run as g
W=os.environ.get('W164','/tmp/claude-0/s/413234451779/scratchpad/fb164a/'); MAIN=R+'status/render-ledger.json'; PR=R+'assets/prompts/fb164a-2026-12-30/'; CAP=7.8
MODEL=g.CFG['models']['nano-banana-2']['id']; PRC=g.CFG['prices_usd'][MODEL]
class lock:
    def __enter__(s): s.f=open(W+'lock','w'); fcntl.flock(s.f,fcntl.LOCK_EX); return s
    def __exit__(s,*a): s.f.close()
def led(lid,**k):
    with lock(): L=g.Ledger(MAIN); L.set(lid,**k); return L
def spent(): return round(sum(v.get('cost_usd') or 0 for k,v in g.Ledger(MAIN).d['jobs'].items() if k.startswith('FB164A-')),4)
def shot(key,prompt,size='1K',ar='1:1',inp=(),note='',live=False,extra=None):
    low=prompt.lower(); assert all(ord(c)<128 for c in prompt),'ascii '+repr([c for c in prompt if ord(c)>127]); assert not any(w in low for w in('placeholder','todo','xxx','supplier'))
    assert not any('/sup/' in p for p in inp),'supplier picture'
    lid='FB164A-'+key; out=W+f'raw/{key}.png'; usd=round(PRC['out'][size]+(1200+1120*len(inp))*PRC['in_per_mtok']/1e6,4)
    if g.Ledger(MAIN).get(lid).get('state') in('sending','generated','failed-billed'): print('skip',lid); return
    if not live: print('dry',lid,size,usd,len(prompt)); return
    with lock():
        t=spent(); assert t+usd<=CAP,f'cap: {t}'
        L=g.Ledger(MAIN); L.set(lid,state='sending',model=MODEL,cost_usd=usd,attempts=1,started=g.now(),stage='fb164a',approval='FB153, FB164',prompt_sha=hashlib.sha256(prompt.encode()).hexdigest()[:16],note=note)
    os.makedirs(PR,exist_ok=True)
    json.dump(dict(id=lid,model=MODEL,image_size=size,aspect_ratio=ar,seed='not seedable',prompt=prompt,input=['our own picture: '+os.path.basename(p)+' sha256 '+hashlib.sha256(open(p,'rb').read()).hexdigest() for p in inp] or 'none (text only)',usd=usd,ledger='status/render-ledger.json',approval='FB153, FB164',note=note,**(extra or {})),open(PR+lid+'.json','w'),indent=1,ensure_ascii=False)
    I=[dict(type='text',text=prompt)]+[dict(type='image',mime_type='image/png',data=g._b64(p)) for p in inp]; img=None
    for n in range(4):
        try: img,_=g.call(MODEL,dict(model=MODEL,input=I,response_modalities=['image'],response_format=dict(type='image',aspect_ratio=ar,image_size=size))); break
        except urllib.error.HTTPError as e:
            b=g._redact(e.read().decode()[:400]); bill=e.code in(401,402,403) or 'prepay' in b.lower() or 'billing' in b.lower(); print('HTTP',lid,e.code,b[:200],flush=True)
            if bill or n==3 or e.code not in(408,429,500,502,503,504): led(lid,state='failed',cost_usd=0,http=e.code,note=b[:300]); return
            time.sleep([15,45,90][n])
        except Exception as e: led(lid,state='failed-billed',note=type(e).__name__+': outcome unknown, not sent again'); print('ERR',lid,type(e).__name__,flush=True); return
    if not img: led(lid,state='failed-billed',note='no image in the return'); print('no image',lid); return
    open(out,'wb').write(img); led(lid,state='generated',output='$HD_SCRATCH/fb164a/raw/'+key+'.png',finished=g.now()); print('ok',lid,usd,'batch',spent(),flush=True); return out
def many(jobs,live,n=4):
    from concurrent.futures import ThreadPoolExecutor as T
    with T(n) as t:
        for f in [t.submit(shot,*a,live=live,**k) for a,k in jobs]:
            try: f.result()
            except AssertionError as e: print('STOP',e)
