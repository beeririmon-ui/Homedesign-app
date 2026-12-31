"""FB170d: --v2 files + manifest--v2.json (nothing old is overwritten)"""
from base import *
import pickle,copy
def why():
  AV='cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master-avocado-green-1pcs'
  return {('mb1','cushions'):'red-brown outline, white gap and black dots removed; edge recoloured from the cloth itself',('mb0','cushions'):'torn black-red line under the cushion and brown corner removed',('mb0','pillowcases'):'dark red wedge between the light pillows is shaded headboard wood now',
 ('mb0','pouf','cognac'):'pinholes on the seams and dark crumbs beside the blanket filled',('mb0','pouf','rattan'):'colour strength down about 25%, shaded side lighter (L 34 to 41)',('mb1','pouf','cognac'):'crumbs of the default duvet moved from the shade map to the plate',('mb1','pouf','rattan'):'sun patch added, colour strength -14%',('mb1','pouf','knit'):'sun patch added',
 ('mb0','throw','green'):'pixels of the room that sat round the blanket moved to the plate',('mb1','throw','green'):'tuft crumbs round the blanket moved to the plate, light duvets are clean',('mb0','throw','linen'):'new clean outline and fringe',('mb1','throw','linen'):'new clean outline; tone brought to MB0 (L 56 to 62, less pink)',('mb0','throw','muslin'):'clean outline',('mb1','throw','muslin'):'clean outline; tone brought to MB0 (warmer, lighter brown)',
 ('mb1','bench-throw','openwork'):'crumbs of the default duvet moved to the plate',('mb1','bench-throw','waffle'):'salmon pink to pale beige',('mb0','nightstand-tray'):'black hole filled with the tray\'s own wood, short soft shade under the dish',('mb1','curtains'):'right panel carried down behind the bed',
 ('mb0','candle-holders'):'redrawn on this table in shade',('mb1','candle-holders'):'redrawn, natural edge and foot',('mb1','planter','tall'):'redrawn from the height of the camera, looking into it',('mb1','planter','belly'):'pixels along the rack moved into the basket',('mb1','magazine-holder'):'bright specks along the frame removed',('mb1','trinket-dish'):'new in this view: stands on the tray'}
def crop(a,t):
  b=(a[...,3]>0) if t=='object' else (np.abs(cv2.GaussianBlur(a[...,:3],(0,0),1)-(255 if t=='dark' else 0)).max(2)>1)
  if not b.any(): return None
  ys,xs=np.where(b);p=0 if t=='object' else 2;return max(0,ys.min()-p),min(H,ys.max()+1+p),max(0,xs.min()-p),min(W,xs.max()+1+p)
def go(ED,PL,M):
  M=copy.deepcopy(M);ch=[];w_=why()
  for (v,s,p),L in ED.items():
    r=[o for o in M['frames'][v]['slots'][s]['options'] if o['product']==p][0];new='sold' if 0 else p
    if s=='planter' and 'belly' in p: new='planter-zendrop-seagrass-belly-38x34'
    for t in('object','dark','light'): r.pop(t,None)
    r['product']=new
    for t in('object','dark','light'):
      if t not in L: continue
      c=crop(L[t],t)
      if c is None: continue
      d=('layers/' if t=='object' else 'relight/')+f'{v}/{s}/';f=d+new+('--v2.png' if t=='object' else f'--{t}--v2.webp');im=(L[t] if t=='object' else L[t][...,:3])[c[0]:c[1],c[2]:c[3]].clip(0,255).round().astype(np.uint8);os.makedirs(A+d,exist_ok=True);cv2.imwrite(A+f,im,[cv2.IMWRITE_PNG_COMPRESSION,9] if t=='object' else [cv2.IMWRITE_WEBP_QUALITY,96])
      r[t]=dict(file=f,x=int(c[2]),y=int(c[0]),w=int(c[3]-c[2]),h=int(c[1]-c[0]))
      if t!='object': r[t]['blend']='multiply' if t=='dark' else 'color-dodge'
    k=[x for q,x in w_.items() if q[0]==v and q[1]==s and (len(q)==2 or q[2] in p)];ch.append(dict(view=v,slot=s,product=new,change=k[0]));assert k,(v,s,p)
  for v in('mb0','mb1'):
    w=M['frames'][v]['slots']['planter']
    for o in w['options']:
      if 'belly' in o['product']: o['product']='planter-zendrop-seagrass-belly-38x34';o['sku']='1775329665785880587';o['size_cm']='38x34'
    w['default']='planter-zendrop-seagrass-belly-38x34';cv2.imwrite(A+f'plate-{v}--v2.png',PL[v].astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,9]);M['frames'][v]['plate']=f'plate-{v}--v2.png';ch.append(dict(view=v,slot='plate',change='takes back the pixels of the default duvet that sat in the blanket, pouf and bench-blanket layers; duvet carried on under the fringe'))
    ch.append(dict(view=v,slot='planter',product='planter-zendrop-seagrass-belly-38x34',change='product id was planter-zendrop-seagrass-belly-38x34-d45-h36; sold as SKU 1775329665785880587 (38x34)'))
  M['version']='v2';M['replaces']='manifest.json';M['changes']=ch;json.dump(M,open(A+'manifest--v2.json','w'),indent=1,ensure_ascii=False);print(len(ch))
