import json,glob,os,re,collections,sys
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))+'/'
W_=os.path.join(os.environ.get('HD_SCRATCH','/tmp/hd-scratch'),'wc','')
os.makedirs(W_+'out',exist_ok=True)
sys.path.insert(0,R+'scripts/sourcing')
import options as OP
cards={}
for f in glob.glob(R+'data/products/**/*.json',recursive=True):
    d=json.load(open(f))
    if isinstance(d,dict) and 'options' in d: d['_f']=f[len(R):]; cards[d['id']]=d
def item(c):
    u=(c.get('supplier') or {}).get('product_url') or ''
    m=re.search(r'item/(\d+)',u) or re.search(r'([0-9A-F]{8}-[0-9A-F-]{20,}|p-\d+|pid=[\w-]+)',u)
    return m.group(1) if m else u
fam=collections.defaultdict(list)
for i,c in cards.items(): fam[item(c)].append(i)
# source option rows of every manifest by layer path
row={}
for f in glob.glob(R+'assets/renders/**/manifest-wheels*.json',recursive=True):
    m=json.load(open(f)); base=os.path.dirname(f)[len(R):]
    for s,w in (m.get('wheels') or {}).items():
        rs=w if isinstance(w,list) else list((w.get('sets') or {}).values())
        for r in rs:
            for k in ('layer','file'):
                if r.get(k):
                    for p in (r[k],os.path.normpath(os.path.join(base,r[k]))): row.setdefault(p,r)
if __name__=='__main__':
    out=[]
    for f in sorted(glob.glob(R+'site/tools/tour/fb148/*.manifest.json')):
        m=json.load(open(f)); fr=os.path.basename(f)[:-14]
        W=m['wheels']; defs={r['slot']:r for r in m['layers']}
        for s,r in defs.items():
            w=W.get(s); sets=[w['sets'][k] for k in w['order']] if w else [r]
            o=[]
            for x in sets:
                q=row.get(x['layer'],{})
                p=(x.get('products') or [{}])[0].get('card_id') or x.get('product')
                o.append((x.get('product'),p if p in cards else None,q.get('option'),q.get('sku'),x['layer']))
            out.append((fr,s,o))
    json.dump(out,open(W_+'wheels.json','w'),indent=1)
    print(len(out)); print(collections.Counter(len(o) for _,_,o in out if any(x[1] for x in o)), 'soon',sum(not any(x[1] for x in o) for _,_,o in out))
    n=0
    for fr,s,o in out:
        for p,c,op,sk,l in o:
            if not c: continue
            cd=cards[c]; L=[]
            for cc in fam[item(cd)]:
                for a in cards[cc]['options']['axes']:
                    if a['id'] in('color','finish','style','other','pattern','wood'): L.append((cc if cc!=c else '', a['id'],[(v['id'],v.get('hex')) for v in a['values']]))
            if sum(len(x[2]) for x in L)>1 or len(L)>1:
                n+=1; print(fr,s,len(o),c,op,sk,'|',cd['colors']['dominant_hex'],(cd.get('materials') or [''])[:2]); 
    print(n)
