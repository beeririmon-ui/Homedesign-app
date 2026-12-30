"""gen.py <specs.json> [ids..] [--live]: text-only stills (nano-banana-2 1K 1:1). A 402 or a billing error stops everything."""
import sys,os,json,hashlib,time,urllib.error
sys.path.insert(0,__import__('os').path.abspath(__import__('os').path.join(__import__('os').path.dirname(__file__),'../../..'))+'/scripts/render'); R=__import__('os').path.abspath(__import__('os').path.join(__import__('os').path.dirname(__file__),'../../..'))+'/'
import gemini_run as g
S=__import__('os').environ.get('W_STILLS30','/tmp/claude-0/s/413234451779/scratchpad/stills/'); MAIN=R+'status/render-ledger.json'; PR=R+'assets/prompts/stills-2026-12-30/'
BACK=("Shot on a seamless warm off-white paper backdrop that sweeps from wall to floor in one even very light warm off-white tone (about #F0E7DB, neither yellow nor grey), no horizon line, no texture, evenly lit everywhere with no bright glow or halo around the product. One large soft key light from the upper left with gentle fill; a soft, gentle contact shadow under the product, falling slightly to the lower right. ")
A=("Camera: a three-quarter view from the front-left, the lens about 30 degrees above the floor plane looking down at the product at an angle, not a top-down flat lay, so the front, the thickness and the sides of the product and the backdrop sweep behind it are visible; ")
LOW=("Camera: a long lens almost at the height of the product's middle, only about 12 degrees above it, vertical lines perfectly straight, so its true outline and proportions read clearly and the opening shows only as a thin ellipse; ")
WALL=("It is fixed on the plain backdrop wall. Camera: a long lens at the height of the product, turned about 30 degrees from the front, vertical lines straight, so its front, its side and its depth from the wall are visible; its soft shadow falls on the wall to the lower right; ")
PEND=("Camera: a long lens at the height of the shade, almost level, vertical lines straight; the cord leaves the frame at the top; no shadow on the backdrop; ")
FR=("the product centred and filling about 78 percent of the square frame, the whole product in frame with clear empty backdrop margins on all sides, nothing cropped or hidden. ")
FRP=("the lamp centred, the shade filling about 70 percent of the square frame, only the cord crosses the top edge. ")
TAIL=("Premium interior catalogue product photograph, photorealistic, crisp true-to-life texture, accurate colours, neutral white balance. No props, no plants, no flowers, no furniture, no people, no text, no logos. ")
ADD=("Only the product, exactly as sold and exactly as described, and nothing else in the frame. The whole product is visible and nothing stands in front of it. The backdrop keeps one even tone right up to the product's edge: no glow, no light spill, no lighter or darker ring around the product, no rim light. Every edge stays crisp and fully defined against the backdrop, light and cream parts too, each with its own soft form shadow. Every shadow falls to the lower right, away from the key light at the upper left; none falls to the left. No lettering, label, tag, dimension line or brand name anywhere.")
LIT="The lamp is switched on and glows a warm 2700 K from within; the light stays inside the shade and does not light the backdrop around it. "
CAM=dict(A=A+FR,L=LOW+FR,W=WALL+FR,P=PEND+FRP)
GREY=("Shot on a seamless plain matt neutral mid-grey paper backdrop that sweeps from wall to floor in one even tone (about #8B8A88, clearly darker than the product), no horizon line, no texture, evenly lit everywhere with no bright glow or halo around the product. One large soft neutral white key light from the upper left with gentle fill; a soft, gentle contact shadow under the product, falling slightly to the lower right. ")
def prompt(s):
    p=prompt0(s)
    if s.get('grey'):
        p=p.replace(BACK,GREY).replace("light and cream parts too, ","").replace("blends into the paper","")
        assert 'F0E7DB' not in p
    return p
def prompt0(s): return "Studio product photograph of one product exactly as described (same shape, proportions, colours and materials): "+s['text'].strip()+' '+(LIT if s.get('lit') else '')+BACK+CAM[s.get('cam','A')]+TAIL+ADD
def main():
    a=[x for x in sys.argv[1:] if x!='--live']; live='--live' in sys.argv
    D=json.load(open(a[0])); ids=a[1:] or list(D)
    model=g.CFG['models']['nano-banana-2']['id']; os.makedirs(PR,exist_ok=True); os.makedirs(S+'raw',exist_ok=True)
    for i in ids:
        s=D[i]; p=prompt(s); low=p.lower()
        assert all(ord(c)<128 for c in p),i; assert not any(w in low for w in('placeholder','todo','xxx','supplier')),i
        t=s.get('take',1); lid='STILLS30-'+i+(f'-t{t}' if t>1 else ''); out=S+f'raw/{i}'+(f'-t{t}' if t>1 else '')+'.png'
        assert t<=2
        if g.Ledger(MAIN).get(lid).get('state') in('sending','generated','failed-billed'): print('skip',lid,flush=True); continue
        if not live: print('dry',lid,len(p)); continue
        usd=0.0675
        if s.get('input'): usd=0.068
        rec=dict(id=lid,still=i,take=t,card=s['card'],sku=s.get('sku'),values=s.get('values'),model=model,image_size='1K',aspect_ratio='1:1',seed=None,facts=s.get('facts'),prompt=p,usd=usd,input='none (text only)' if not s.get('input') else 'our own render: '+s['input'],ledger='status/render-ledger.json',approval='FB153',output=f'$HD_SCRATCH/stills/raw/{os.path.basename(out)}')
        json.dump(rec,open(PR+lid+'.json','w'),indent=1,ensure_ascii=False)
        inp=[dict(type='text',text=p)]
        if s.get('input'): inp.append(dict(type='image',mime_type='image/png',data=g._b64(s['input'])))
        g.Ledger(MAIN).set(lid,state='sending',model=model,cost_usd=usd,attempts=1,started=g.now(),stage='stills30',approval='FB153',prompt_sha=hashlib.sha256(p.encode()).hexdigest()[:16],note=f"STILLS30 {s['card']} take {t}")
        for n in range(3):
            try:
                img,resp=g.call(model,dict(model=model,input=inp,response_modalities=['image'],response_format=dict(type='image',aspect_ratio='1:1',image_size='1K'))); break
            except urllib.error.HTTPError as e:
                b=g._redact(e.read().decode()[:400]); bill=e.code in(401,402,403) or 'prepay' in b.lower() or 'billing' in b.lower() or 'credit' in b.lower() or 'exceeded your current' in b.lower()
                if bill or n==2 or e.code not in(408,429,500,502,503,504):
                    g.Ledger(MAIN).set(lid,state='failed',cost_usd=0,http=e.code,note=b[:300]); print('HTTP',e.code,b[:300],flush=True)
                    if bill: print('BILLING STOP'); sys.exit(5)
                    img=None; break
                time.sleep([10,30][n])
            except Exception as e:
                g.Ledger(MAIN).set(lid,state='failed-billed',note=f'{type(e).__name__}: outcome unknown, not sent again'); print('ERR',i,type(e).__name__,flush=True); img=None; break
        else: img=None
        if not img:
            if g.Ledger(MAIN).get(lid).get('state')=='sending': g.Ledger(MAIN).set(lid,state='failed-billed',note='no image in the return')
            continue
        open(out,'wb').write(img); L=g.Ledger(MAIN); L.set(lid,state='generated',output=rec['output'],finished=g.now()); print('ok',lid,'ledger total',L.d['spent_usd'],flush=True)
if __name__=='__main__': main()
