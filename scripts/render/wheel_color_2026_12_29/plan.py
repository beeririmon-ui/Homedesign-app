from wclib import *
import numpy as np, cv2
def lab(h):
    b=np.float32([[[int(h[i:i+2],16)/255 for i in (5,3,1)]]]); return cv2.cvtColor(b,cv2.COLOR_BGR2LAB)[0,0].astype(float)
W=json.load(open(W_+'wheels.json'))
SC=['nordic','japandi','boho','mediterranean','modern-country']
def ss(c): return {s:v['score'] for s,v in (cards[c].get('style_scores') or {}).items() if s in SC}
# family key -> colours: name, hex, source, sku-value test, scores per style (None = the source card's own)
E={}
def add(k,name,hx,src,val,scores,note=''): E.setdefault(k,[]).append(dict(name=name,hex=hx,src=src,val=val,scores=scores,note=note))
def sib(k,name,card,val,over=None):
    s=ss(card); add(k,name,cards[card]['colors']['dominant_hex'],'dominant_hex of the card '+card,val,over or s)
PL='2412080839231604500'
sib(PL,'rain dew linen','pillowcase-cj-pure-linen-envelope-pair-48x74','a-pair-of-rain-and-dew-hemp')
sib(PL,'caramel','pillowcase-cj-washed-linen-envelope-pair-48x74-caramel','caramel-pairs')
sib(PL,'light khaki','pillowcase-cj-washed-linen-envelope-pair-48x74-light-khaki','light-khaki-pair')
sib(PL,'half white','pillowcase-cj-washed-linen-envelope-pair-48x74-half-white','half-white-pair')
add(PL,'hay green','LAB:46,-5.1,20.3','midway between the dominant_hex of pillowcase-cj-washed-linen-envelope-pair-48x74-hay-green (#5E6340) and the approved studio still of that SKU, which is more olive','hay-green-pairs',ss('pillowcase-cj-washed-linen-envelope-pair-48x74-hay-green'),'the two sources disagree by dE 19: check against the SKU photo')
B='2512150635481627600'
sib(B,'linen brown','bedspread-cj-waffle-gauze-fringe-150x200','linen-brown'); 
sib(B,'coffee','bedspread-cj-waffle-gauze-fringe-150x200-coffee','coffee')
add(B,'green','LAB:47.2,-6.8,28.1','midway between the dominant_hex of bedspread-cj-waffle-gauze-fringe-150x200-green (#5F6A3A) and the approved studio still of that SKU, which is more olive','green',ss('bedspread-cj-waffle-gauze-fringe-150x200-green'),'the two sources disagree by dE 16: check against the SKU photo')
sib(B,'white','bedspread-cj-waffle-gauze-fringe-150x200-white','white')
Q='2603130535281638600'
qs=ss('bedspread-cj-six-layer-gauze-quilt')
add(Q,'matcha','#C9C7B2','dominant_hex of bedspread-cj-six-layer-gauze-quilt','16-matcha-green',qs)
add(Q,'beige khaki','#E6DACB','secondary_hex of bedspread-cj-six-layer-gauze-quilt (the note names it: Beige Khaki)','04-beige-khaki',qs)
sib(Q,'light gray','bedspread-cj-six-layer-gauze-150x200-light-gray','13-light-gray')
sib(Q,'light yellow','bedspread-cj-six-layer-gauze-150x200-light-yellow','08-light-yellow')
M='1005012654556353'
for n in 'lake-blue light-gray beige white sage-green dark-blue matcha-green'.split(): sib(M,n.replace('-',' '),'bench-throw-aliexpress-muslin-6-layer-%s-130x150-556353'%n,n)
T='2603250230561606300'
sib(T,'light green','throw-cj-cotton-linen-200x230-light-green','light-green'); sib(T,'brown','throw-cj-cotton-linen-200x230-brown','brown')
F='2602051022191606300'
for n,v in (('light-grey','light-grey'),('dark-green','dark-green'),('turmeric','turmeric'),('beige','beige')): sib(F,n.replace('-',' '),'throw-cj-waffle-blanket-200x230-'+n,v)
G='2607300752021612600'
for n in ('smoke-green','white','vintage-brown'): sib(G,n.replace('-',' '),'pillowcase-cj-double-gauze-ruffle-pair-48x74-'+n,'SKU:'+cards['pillowcase-cj-double-gauze-ruffle-pair-48x74-'+n]['supplier']['sku'])
C='2411080726491625400'
sib(C,'light beige','curtains-cj-japanese-linen-half-shade-200x260-light-beige','light-beige'); sib(C,'brown','curtains-cj-japanese-linen-half-shade-200x260-brown','brown')
L='1005009296984737'
cs=ss('cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master')
pc='secondary_hex of pillowcases-aliexpress-french-flax-linen-envelope-50x70 (same listing and cloth)'
add(L,'linen','#D8CCB8','dominant_hex of pillowcases-aliexpress-french-flax-linen-envelope-50x70 (SKU linen-1pcs, same listing and cloth)','linen-1pcs',cs)
add(L,'ivory','#EEE8DC',pc,'ivory-1pcs',cs)
add(L,'pea green','LAB:66.1,-6.3,16.3','midway between the dominant_hex of cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master (#A6AC86, SKU pea-green-1pcs) and the approved studio still of that SKU','pea-green-1pcs',cs,'the two sources disagree by dE 9: check against the SKU photo')
add(L,'rust red','#B35A45',pc,'rust-red-1pcs',{'mediterranean':8.5,'boho':8.5})
H='1005012882139719'
hs=ss('hand-towel-aliexpress-pure-linen-towel-38x55'); n_='secondary_hex of hand-towel-aliexpress-pure-linen-towel-38x55'
add(H,'terracotta','#B5603F',n_,'terracota',{'boho':7.5,'mediterranean':8.0}); add(H,'linen','#C9BBA5',n_,'linen',hs); add(H,'moss green','#5F6B3A',n_,'moss-green',{'boho':7.5,'mediterranean':8.0})
D='1005013107568882'
add(D,'brown','#A88868','options hex of the card (not the name table)','brown',{'modern-country':7.0},'the ivory has the 8.0; the brown is inside the honey oak / brass of the Bible: the designer confirms')
def ax(card,k,allow):
    d=cards[card]
    for a in d['options']['axes']:
        for v in a['values']:
            if v['id'] in allow: add(k,v['id'].replace('-',' '),v['hex'],'options hex of the card (not the name table)',v['id'],allow[v['id']])
ax('bench-throw-cj-cotton-waffle-blanket-150x200','bench-throw-cj-cotton-waffle-blanket-150x200',{'khaki':{'modern-country':7.0,'nordic':7.0},'white':{'nordic':8.0,'modern-country':7.0},'silver-gray':{'nordic':7.5}})
ax('bench-throw-cj-openwork-knit-fringe-throw','bench-throw-cj-openwork-knit-fringe-throw',{'turmeric':{'boho':7.0},'beige':{'boho':7.0},'khaki':{'boho':7.0}})
ax('storage-basket-cj-cotton-rope-basket-43x33x19','storage-basket-cj-cotton-rope-basket-43x33x19',{'light-grey':{'nordic':7.0},'dark-grey':{'nordic':7.0},'rust':{'mediterranean':7.0}})
BM='bath-mat-cj-tufted-cotton-frame-beige-40x60'
add(BM,'frame beige','#EFE6D5','dominant_hex of the card','return-frame-beige',ss(BM))
MG='bedspread-cj-muslin-grid-gauze-sage-160x220'
add(MG,'white','#EBE9DF','measured in the supplier photo (notes: White lit)','white',{'modern-country':7.0,'nordic':7.0},'the designer scored the sage SKU')
SK='sofa-cover-cj-cotton-muslin-fringe'
fl='SKU photo Lab measured 2026-12-01 (wm-wheels-r2, sku_to_lab)'
add(SK,'flax brown','LAB:56.41,4.41,12.33',fl,'flax-brown',{'boho':8.0,'japandi':7.0,'modern-country':7.5,'mediterranean':8.0}); add(SK,'clay','LAB:24.97,7.59,8.47',fl,'clay',{'boho':8.0}); 
add(SK,'white','#EEE8DD','dominant_hex of the card','white',ss(SK))
def tl(e): return np.array([float(x) for x in e['hex'][4:].split(',')]) if e['hex'].startswith('LAB') else lab(e['hex'])
def famkey(c):
    it=item(cards[c]).replace('p-','')
    return it if it in E else (c if c in E else None)
SRC=dict()
def srclab(c,op,layer):
    """the SKU colour of an existing option, for the dE between the options"""
    d=cards[c]; h=d['colors']['dominant_hex']
    k=famkey(c); col=((op or {}).get('color') or '').lower().replace('-',' ')
    if k==L and col in('sage','rust'): return lab({'sage':'#A6AC86','rust':'#B35A45'}[col]),col
    if k==H and col in('caramel','olive'): return lab({'caramel':'#A0663A','olive':'#5F6B3A'}[col]),col
    if k and col:
        for e in E[k]:
            if e['name'] in col or col in e['name']: return tl(e),e['name']
        nm=OP.color_of(col)[1]
        extra={'deep chestnut':'#7A5A40','earthy orange':'#B8622E','moss green':'#6B7046','pecan':'#6E4B35','dusty pink':'#C99A93','dark grey':'#646462','khaki':'#BFAE8A','olive green':'#77784A','coffee':'#A88763'}.get(col)
        if extra or nm: return lab(extra or nm),col+' (name)'
    if col:
        if k==L and col in('sage','rust'): return lab({'sage':'#A6AC86','rust':'#B35A45'}[col]),col
        if k==H and col in('caramel','olive'): return lab({'caramel':'#A0663A','olive':'#5F6B3A'}[col]),col
        extra={'deep chestnut':'#7A5A40','earthy orange':'#B8622E','moss green':'#6B7046'}.get(col)
        if extra: return lab(extra),col
    return (lab(h),'dom') if h else (None,None)
if __name__=='__main__':
    tot=collections.Counter()
    for fr,s,o in W:
        st=fr.split('.')[1]; ex=[(c,)+srclab(c,op,l) for p,c,op,sk,l in o if c]
        for p,c,op,sk,l in o:
            if not c: continue
            k=famkey(c)
            if not k: continue
            own=srclab(c,op,l)
            for e in E[k]:
                sc=e['scores'].get(st)
                t=tl(e); de=[round(float(np.linalg.norm(t-x[1])),1) if x[1] is not None else None for x in ex]
                ok=sc is not None and sc>=7 and all(d is None or d>=12 for d in de)
                if ok:
                    tot[fr]+=1
                    print(fr,s,'n%d'%len(o),c,json.dumps(op),own[1],np.round(own[0],0) if own[0] is not None else None,'->',e['name'],np.round(t,0),'score',sc,'dE',de)
                elif sc is not None and sc>=7 and min(d for d in de if d is not None)>7: print('    near',fr,s,c,e['name'],de)
    print(sum(tot.values()))
