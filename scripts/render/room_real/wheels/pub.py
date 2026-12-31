"""files + manifest. pub.py [root]"""
import sys;from build import *
import importlib.util,shutil
sp=importlib.util.spec_from_file_location('xport',R+'scripts/render/room_whole/export.py');X=importlib.util.module_from_spec(sp);sp.loader.exec_module(X)
# no product size exists (only the 21x21x16 cm package), so the option is left out in both views
MISSING={'planter-aliexpress-nordic-style-natural-seagrass-839727':'no product size; only the package size (21x21x16 cm) is known'}
MISSING['nightstand-vase-cj-wabi-stoneware-flared-23']='its only SKU most likely ships a different, round vase'
OG='cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master-olive-green-1pcs';AV='cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master-avocado-green-1pcs'   # SKU 12000048653852253
def renamed(sl):
  t=json.dumps(sl);return json.loads(t.replace(OG,AV))
def go(root,drop=()):
  shutil.rmtree(root+'layers',ignore_errors=True) if root.startswith(S) else None;shutil.rmtree(root+'relight',ignore_errors=True) if root.startswith(S) else None
  os.makedirs(root,exist_ok=True);F={}
  sl={v:OLD['frames'][v]['slots'] for v in('mb0','mb1')};sl['mb0']={**{k:w for k,w in sl['mb0'].items() if k!='magazine-holder'},'pouf':sl['mb1']['pouf']}
  sl=renamed(sl)
  for v in('mb0','mb1'):
    O=pickle.load(open(S+f'def-{v}.pkl','rb'));O.update({k:q for k,q in pickle.load(open(S+f'opt-{v}.pkl','rb')).items()});O={(k[0],k[1],AV if k[2]==OG else k[2]):q for k,q in O.items() if k not in drop and k[2] not in MISSING}
    order={s:[o['product'] for o in w['options']] for s,w in sl[v].items()}
    for s in order:
      for o in [o['product'] for o in sl['mb1'].get(s,sl[v][s])['options']]+[o['product'] for o in sl['mb0'].get(s,sl[v][s])['options']]:
        if o not in order[s]: order[s].append(o)
    cards={o['product']:o['card_id'] for f in sl.values() for w in f.values() for o in w['options']}
    rows=X.write(O,v,root,order,cards)
    for s,w in sl[v].items():
      df=w['default']
      if s in('bedding','curtains','pillowcases'): rows.setdefault(s,dict(z=Zs[s],options=[]))['options'].insert(0,dict(product=df,card_id=cards[df],in_plate=True))
      rows[s]=dict(z=rows[s]['z'],default=df,options=sorted(rows[s]['options'],key=lambda r:order[s].index(r['product'])))
      no=[o for o in order[s] if o in MISSING];miss=[o for o in order[s] if o not in MISSING and o not in [r['product'] for r in rows[s]['options']]]
      if no: rows[s]['missing']=[dict(product=o,why=MISSING[o]) for o in no]
      if miss: rows[s]['other_view_only']=miss
    for r in rows['cushions']['options']:
      if r['product']==AV: r['sku']='12000048653852253'
    shutil.copy(S+f'plate-{v}.png',root+f'plate-{v}.png');F[v]=dict(plate=f'plate-{v}.png',picture=f'{v}--v3.png',slots=dict(sorted(rows.items(),key=lambda t:t[1]['z'])))
  M=dict(id='room-real-boho-master-2026-12-31',approval='FB169, FB170',canvas=OLD['canvas'],position=OLD['position'],compose=OLD['compose'],frames=F);json.dump(M,open(root+'manifest.json','w'),indent=1,ensure_ascii=False);return M
# strict: this bowl was drawn beyond the corner of the default tray in the second view (floats)
DROP={('mb1','trinket-dish','trinket-dish-cj-reactive-glaze-oval-dish-9-suiyuan')}
if __name__=='__main__': go(sys.argv[1] if len(sys.argv)>1 else S+'pub/',DROP);print('ok')
