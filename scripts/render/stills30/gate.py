import sys,os,json,re,subprocess; S=__import__('os').environ.get('W_STILLS30','/tmp/claude-0/s/413234451779/scratchpad/stills/'); sys.path.insert(0,S); sys.path.insert(0,__import__('os').path.abspath(__import__('os').path.join(__import__('os').path.dirname(__file__),'../../..'))+'/scripts/render')
import numpy as np,cv2
from lmap import M; import recipes; from gemini_run import de00
L=json.load(open(S+'looks.json')); T=__import__('os').path.abspath(__import__('os').path.join(__import__('os').path.dirname(__file__),'../../..'))+'/assets/renders/tools/stills/pixcheck.py'
def nm(u): return re.sub(r'[^A-Za-z0-9._-]','_',u.split('?')[0].split('/')[-1])[-90:]
lab=lambda im:cv2.cvtColor(im.astype(np.float32)/255,cv2.COLOR_BGR2LAB)
def main(v):
    lo,hi=np.percentile(v[:,0],[25,85]); return np.median(v[(v[:,0]>=lo)&(v[:,0]<=hi)],0)
def hl(h): h=h.lstrip('#'); return lab(np.uint8([[[int(h[4:6],16),int(h[2:4],16),int(h[:2],16)]]]))[0,0]
def em(a,b):   # b brought to a's lightness (exposure matched)
    f=lambda c:np.clip(cv2.cvtColor(np.float32(c)[None,None],cv2.COLOR_LAB2BGR)[0,0],1e-4,1); lin=lambda s:np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4); sr=lambda l:np.where(l<=.0031308,l*12.92,1.055*l**(1/2.4)-.055)
    x,y=lin(f(a)),lin(f(b)); w=np.array([.0722,.7152,.2126]); z=np.clip(sr(y*(x@w)/(y@w)),0,1); return cv2.cvtColor(np.float32(z)[None,None],cv2.COLOR_BGR2LAB)[0,0]
G=json.load(open(S+'gate.json')) if os.path.exists(S+'gate.json') else {}
by={}
for k,i in M.items(): by.setdefault(i,[]).append(k)
ids=sys.argv[1:] or [i for i in by if i not in G]
env=dict(os.environ,HD_SCRATCH='/tmp/claude-0/s/413234451779/scratchpad')
for i in ids:
    if not os.path.exists(S+f'out/{i}.done'): print('not ready',i); continue
    d=S+f'sup/k_{i}'; os.makedirs(d,exist_ok=True); n=0
    for k in by[i]:
        for u in [L[k]['image']]+L[k]['urls']:
            p=S+'sup/'+nm(u) if u else ''
            if u and os.path.exists(p) and not os.path.exists(f'{d}/{nm(u)}.jpg'): os.link(p,f'{d}/{nm(u)}.jpg')
    r=subprocess.run(['python3.12','-I','-B',T,S+f'out/{i}.png',f'k_{i}',S+f'out/{i}-mask.png'],capture_output=True,text=True,env=env)
    try: px=json.loads(r.stdout)
    except Exception: px=dict(verdict='ERR '+r.stderr[-200:])
    im=lab(cv2.imread(S+f'out/{i}.png')); m=cv2.erode((cv2.imread(S+f'out/{i}-mask.png',0)>127).astype(np.uint8),np.ones((7,7),np.uint8))>0; c=main(im[m]); x=L[by[i][0]]
    src='card hex'; ref=None; t=recipes.R[i][1].get('hex')
    ph=cv2.imread(S+'sup/'+nm(x['image'])) if x['image'] else None
    if t: ref=hl(t); src='SKU colour read from the photo'
    elif ph is not None:
        p=lab(ph); wh=(p[...,0]>93)&(np.hypot(p[...,1],p[...,2])<6)
        if wh.mean()>.45 and (~wh).sum()>2000: ref=main(p[cv2.erode((~wh).astype(np.uint8),np.ones((5,5),np.uint8))>0]) if cv2.erode((~wh).astype(np.uint8),np.ones((5,5),np.uint8)).sum()>500 else None; src='SKU photo on white'
    if ref is None and x['hex']: ref=hl(x['hex']); src='card hex'
    e=None if ref is None else round(float(de00(c,em(c,ref))),1); e2=None if ref is None else round(float(de00(c,ref)),1)
    q=json.load(open(S+f'out/{i}.json')); G[i]=dict(pix=px.get('verdict'),photos=px.get('photos'),inl=px.get('max_inliers'),ncc=(px.get('worst') or {}).get('ncc_hf'),de00_exposure_matched=e,de00=e2,colour_ref=src,lab=[round(float(v),1) for v in c],**{k:q[k] for k in('bg','edgeL','hw','fill','centre','rmax','lighter_ring','shadow_R_L')})
    json.dump(G,open(S+'gate.json','w'),indent=0); print(i,G[i]['pix'],G[i]['inl'],G[i]['ncc'],'dE',e,e2,src,flush=True)
