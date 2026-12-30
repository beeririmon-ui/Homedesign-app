import json,glob,urllib.request,time,os
R='/home/user/homedesign-app/';S='/tmp/claude-0/s/413234451779/scratchpad/pilot/ref/'
W={'nv':'vase-aliexpress-vintage-distressed-clay-vase-589009','tray':'nightstand-tray-aliexpress-acacia-rounded-rect-tray-30x20','plate':'wall-decor-cj-braided-corn-husk-round-40','sill':'vase-cj-coarse-sand-white-tall','pouf':'pouf-cj-moroccan-oiled-leather-cognac-45','sconce':'wall-sconce-aliexpress-rattan-bamboo-wall-lamp-671943','dish':'trinket-dish-aliexpress-retro-raw-rim-dish-8-5','throw':'bedspread-cj-waffle-gauze-fringe-150x200','candle':'candle-holders-aliexpress-ridged-chamberstick-swan-handle-bronze','basket':'planter-zendrop-seagrass-belly-38x34'}
idx={}
for f in glob.glob(R+'data/products/**/*.json',recursive=True):
  try:c=json.load(open(f));idx[c['id']]=c
  except Exception: pass
for k,i in W.items():
  c=idx.get(i) or next((idx[x] for x in idx if x.startswith(i)),None)
  if not c: print('none',i);continue
  for n,u in enumerate(c['images']['urls'][:6]):
    p=S+f'{k}-{n}.img'
    if os.path.exists(p): continue
    try: open(p,'wb').write(urllib.request.urlopen(u,timeout=12).read())
    except Exception as e: print(k,n,type(e).__name__)
    time.sleep(1)
