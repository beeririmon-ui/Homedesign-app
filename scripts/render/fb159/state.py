"""state.py ($0): the wheels as the site will show them: the MOCK65 room manifests (copied to $FB159/state) + the MOCK66 lists."""
import json,glob,os
REPO=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))));SC=os.environ['FB159']
J=lambda f:json.load(open(f,encoding='utf-8'))
def load():
    st={}
    for f in glob.glob(SC+'/state/*.manifest.json'):
        m=J(f);n=os.path.basename(f)[:-14]
        o={'plate':m['plate'],'canvas':m['canvas'],'light':m.get('light') or [],'slots':{}}
        for r in m['layers']:
            o['slots'][r['slot']]={'z':r['z'],'opts':[dict(key=r['product'],product=r['product'],layer=r['layer'],shadow=r.get('shadow'),light=r.get('light'),default=True,cur='wc')]}
        for s,w in m['wheels'].items():
            q=o['slots'].setdefault(s,{'z':0,'opts':[]})
            d=q['opts'][0]['layer'] if q['opts'] else None
            for k in w['order']:
                e=w['sets'][k]
                if e['layer']==d: q['opts'][0].update(key=k,product=(e.get('products') or [{}])[0].get('card_id') or e['product'],meta=e)
                else: q['opts'].append(dict(key=k,product=(e.get('products') or [{}])[0].get('card_id') or e['product'],layer=e['layer'],shadow=e.get('shadow'),light=e.get('light'),default=False,meta=e,cur='wc'))
        st[n]=o
    for f in ('mock66-site-changes-2026-12-30','mock66-site-changes-fb158-2026-12-30'):
        for e in J(f'{REPO}/docs/qa/{f}.json')['entries']:
            if e['frame'] not in st or not e.get('layer'): continue
            q=st[e['frame']]['slots'].setdefault(e['slot'],{'z':e['z'] or 0,'opts':[]});O=q['opts'];a=e['action']
            if e['z'] is not None: q['z']=e['z']
            ol=e.get('old_layer')
            if a=='remove_option': q['opts']=[x for x in O if x['layer']!=e['layer']];continue
            if a=='set_sale':
                for x in O:
                    if x['layer']==e['layer']: x['sale']='soon'
                continue
            if a=='set_variant':
                for x in O:
                    if x['layer']==e['layer']: x['variant']=e['option'];x['sku']=e['sku']
                continue
            n=dict(key=e['step'],product=e['product'],layer=e['layer'],shadow=e.get('shadow'),light=e.get('light'),default=bool(e['default']),option=e['option'],sku=e['sku'],hold=e['hold'],cur=f[:6])
            h=[i for i,x in enumerate(O) if x['layer'] in (ol,e['layer'])]
            if a in('replace','replace_product') and not h: print('no old',e['frame'],e['slot'],e['step'],a)
            if h:
                old=O[h[0]]
                n['meta']=old.get('meta'); 
                if a=='replace': n['default']=old['default'];n['key']=old['key']
                O[h[0]]=n
            else: O.append(n)
            if n['default']:
                for x in O: x['default']=x is n
    return st
if __name__=='__main__':
    st=load();print(len(st));print({f:len(s['slots']) for f,s in st.items()})
    for f,s in st.items():
        for k,q in s['slots'].items():
            if sum(x['default'] for x in q['opts'])!=1: print('default?',f,k,[x['key'] for x in q['opts']])
            for x in q['opts']:
                for a in('layer','shadow'):
                    if x.get(a) and not os.path.exists(REPO+'/'+x[a]): print('missing',f,k,x[a])
