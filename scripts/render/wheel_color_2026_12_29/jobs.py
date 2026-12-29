from plan import *
S={ # frame-group: (frames, slot, source match, [colours])
}
J=[]
def j(frames,slot,src,cols,opt=None):
    for f in frames.split(): 
        for c in cols: J.append((f,slot,src,opt,c))
CU='cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master'
j('master.nordic master-mb1.nordic','cushions',CU,['linen','ivory'])
j('master.modern-country master-mb1.modern-country','cushions',CU,['ivory'])   # linen: dE 6 from the floral pair in the room
j('girl.modern-country','cushions',CU,['linen','ivory'])
j('boy.japandi','cushions',CU,['pea green'])   # linen: dE 9 from the ivory in the room
j('girl.japandi','cushions',CU,['linen','pea green'])
j('boy.mediterranean','cushions',CU,['linen','pea green'])
HT='hand-towel-aliexpress-pure-linen-towel-38x55'
j('bath.mediterranean','hand-towel',HT,['linen','terracotta'],'Caramel')
PE='pendant-aliexpress-scalloped-pleated-shade-26-ivory'
# pendant brown: dropped, a lit shade changes its light with its colour
j('master-mb1.modern-country','bench-throw','bench-throw-aliexpress-muslin-6-layer-sage-green-130x150-556353',['matcha green'])
j('master-mb1.nordic','bench-throw','bench-throw-aliexpress-muslin-6-layer-light-gray-130x150-556353',['beige'])
WG='bedspread-cj-waffle-gauze-fringe-150x200'
j('boy.boho','bedspread',WG,['linen brown','coffee'],'Deep Chestnut')
j('girl.boho','bedspread',WG,['coffee','green'],'Linen Brown')
j('boy.mediterranean','bedspread',WG,['linen brown'],'coffee')
# med girl white: dropped, the source layer has torn pieces at the bed post
j('entry-hdx.boho entry-ht.boho','bench-throw',WG,['linen brown','green'],'Deep Chestnut')
j('entry-hdx.boho entry-ht.boho','bench-throw','bench-throw-cj-openwork-knit-fringe-throw',['turmeric'])
SB='storage-basket-cj-cotton-rope-basket-43x33x19'
j('bath.nordic','storage-basket',SB,['light grey','dark grey'])
j('boy.boho girl.boho','pillowcase','pillowcase-cj-pure-linen-envelope-pair-48x74',['hay green'])
j('bath.mediterranean bath-b1.mediterranean','bath-mat','bath-mat-cj-tufted-cotton-frame-beige-40x60',['frame beige'])
j('boy.modern-country','bedspread','bedspread-cj-muslin-grid-gauze-sage-160x220',['white'])
j('boy.modern-country girl.modern-country','bedspread','bedspread-cj-six-layer-gauze-quilt',['light yellow'])
j('work.modern-country','chair-throw','bedspread-cj-six-layer-gauze-quilt',['light yellow'])
j('work.modern-country','chair-throw','bench-throw-cj-waffle-blanket-200x230-beige',['dark green'])
# work nordic light grey: dE 9 from the light gray in the room
if 0: j('work.nordic','chair-throw','throw-cj-waffle-blanket-200x230-beige',['light grey'])
# white ruffle: dE 8 from the linen ruffle in the room
if 0: j('girl.modern-country','pillowcase','pillowcase-cj-double-gauze-ruffle-pair-48x74-smoke-green',['white'])
j('entry-h0.modern-country','bench-throw','bench-throw-cj-cotton-waffle-blanket-150x200',['khaki'])
# flax brown (boho work): dropped, a cool grey-brown in golden light
j('work.boho','chair-throw',WG,['green'],'Coffee')
def sku_for(e,src):
    """the SKU of this colour, in the same size as the layer's SKU; from the options of the family's cards"""
    c=cards[src]; k=item(c)
    if e['val'].startswith('SKU:'):
        return [s for x in fam[k] for s in cards[x]['options']['skus'] if s['id']==e['val'][4:]][:1]
    ds=next(s for s in c['options']['skus'] if s['id']==c['options']['default_sku'])
    size={a:v for a,v in ds['values'].items() if a in('size','set')}
    if len(ds['values'])==1 and 'room' in ds['values'].values(): size={}
    if src.startswith('bedspread-cj-waffle') or src.startswith('bedspread-cj-six'): size={'size':'150x200'}
    if 'waffle-blanket-200x230' in src: size={'size':'200x230'}
    out={}
    for x in fam[k]:
        for s in cards[x]['options']['skus']:
            if e['val'] in s['values'].values() and all(s['values'].get(a)==v for a,v in size.items()): out[s['id']]=s
    return list(out.values())
if __name__=='__main__':
    print(len(J))
    seen=set()
    for f,slot,src,opt,col in J:
        e=next(x for x in E[famkey(src)] if x['name']==col)
        sk=sku_for(e,src)
        if (src,col) in seen: continue
        seen.add((src,col)); print(src,'|',col,e['hex'],'|',[(s['id'],s['values'],s.get('stock'),s['price']) for s in sk])
