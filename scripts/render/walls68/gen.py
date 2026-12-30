"""gen.py <key> <spec.json entry> live : one paid call, ledger + prompt record. No supplier picture is ever sent."""
import sys,os,json,hashlib,time,urllib.error
sys.path.insert(0,'/home/user/homedesign-app/scripts/render'); sys.path.insert(0,'/home/user/homedesign-app/scripts/render/stills30')
import gemini_run as g, importlib.util
sp=importlib.util.spec_from_file_location('s30','/home/user/homedesign-app/scripts/render/stills30/gen.py'); s30=importlib.util.module_from_spec(sp); sp.loader.exec_module(s30)
R='/home/user/homedesign-app/'; W=__import__('os').environ.get('W68','/tmp/claude-0/s/413234451779/scratchpad/walls-stills/'); MAIN=R+'status/render-ledger.json'; PR=R+'assets/prompts/walls-stills-2026-12-30/'
def shot(key,prompt,size='1K',ar='1:1',inp=None,note='',live=False,extra=None):
    low=prompt.lower(); assert all(ord(c)<128 for c in prompt),'ascii'; assert not any(w in low for w in('placeholder','todo','xxx','supplier'))
    lid='WS30-'+key; out=W+f'raw/{key}.png'; model=g.CFG['models']['nano-banana-2']['id']; pr=g.CFG['prices_usd'][model]
    usd=round(pr['out'][size]+(1200+(1120 if inp else 0))*pr['in_per_mtok']/1e6,4)
    if g.Ledger(MAIN).get(lid).get('state') in('sending','generated','failed-billed'): print('skip',lid); return
    if not live: print('dry',lid,size,usd,len(prompt)); return
    os.makedirs(PR,exist_ok=True)
    json.dump(dict(id=lid,model=model,image_size=size,aspect_ratio=ar,seed='not seedable',prompt=prompt,input='none (text only)' if not inp else 'our own drawing in code: '+os.path.basename(inp)+' sha256 '+hashlib.sha256(open(inp,'rb').read()).hexdigest(),usd=usd,ledger='status/render-ledger.json',approval='FB153, FB163',note=note,**(extra or {})),open(PR+lid+'.json','w'),indent=1,ensure_ascii=False)
    I=[dict(type='text',text=prompt)]+([dict(type='image',mime_type='image/png',data=g._b64(inp))] if inp else [])
    g.Ledger(MAIN).set(lid,state='sending',model=model,cost_usd=usd,attempts=1,started=g.now(),stage='walls-stills',approval='FB153, FB163',prompt_sha=hashlib.sha256(prompt.encode()).hexdigest()[:16],note=note)
    img=None
    for n in range(4):
        try: img,_=g.call(model,dict(model=model,input=I,response_modalities=['image'],response_format=dict(type='image',aspect_ratio=ar,image_size=size))); break
        except urllib.error.HTTPError as e:
            b=g._redact(e.read().decode()[:400]); print('HTTP',e.code,b[:300],flush=True)
            bill=e.code in(401,402,403) or 'prepay' in b.lower()
            if bill or n==3 or e.code not in(408,429,500,502,503,504):
                g.Ledger(MAIN).set(lid,state='failed',cost_usd=0,http=e.code,note=b[:300]); sys.exit(5 if bill else 1)
            time.sleep([15,45,90][n])
        except Exception as e:
            g.Ledger(MAIN).set(lid,state='failed-billed',note=type(e).__name__+': outcome unknown, not sent again'); print('ERR',type(e).__name__); return
    if not img: g.Ledger(MAIN).set(lid,state='failed-billed',note='no image in the return'); print('no image'); return
    open(out,'wb').write(img); L=g.Ledger(MAIN); L.set(lid,state='generated',output='$HD_SCRATCH/walls-stills/raw/'+key+'.png',finished=g.now()); print('ok',lid,usd,'total',L.d['spent_usd'],flush=True)
