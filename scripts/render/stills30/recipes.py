"""the post of every still: id -> (tool, params). flat = divided backdrop (shot on cream), grey = cut from a grey backdrop, ex = an existing still, pair = twice the same picture"""
import sys; sys.path.insert(0,'/tmp/claude-0/s/413234451779/scratchpad/stills')
import os,json,time
S=__import__('os').environ.get('W_STILLS30','/tmp/claude-0/s/413234451779/scratchpad/stills/')
DU=[float(x) for x in open(S+'duvet.ex').read().split(',')]
R={}
def r(i,tool='flat',**k): R[i]=(tool,k)
r('stripe-bookends'); r('steel-brush'); r('linen-wave',vs=.86); r('linen-wave-pair','pair',src='linen-wave'); r('chunky-rope',hex='E0D5C5',Lg=.5); r('ring-vase','grey',hex='DDD3C6',flip=True,Lg=.9,sh=1.5)
for n,h in dict(milktea='C8B48E',darkgreen='77846F',khaki='AC9F90',lightgray='ABA79F',silvergray='C0C1C2',yellow='D4B25F',beangreen='B0B795').items(): r('duvet-'+n,src='duvet-milktea',hex=h,Lg=.9)
r('gauze-khaki'); r('moon-jar-black'); r('paddles',hs=1.18); r('waffle-white','grey',src='waffle-towels',hex='E9E6E1',Lg=.8); r('waffle-beige','grey',src='waffle-towels',hex='C6BBA6',Lg=1.); r('waffle-pink','grey',src='waffle-towels',hex='CBA7A0',Lg=1.)
r('patina-set'); r('wood-post'); r('arc-bedding'); r('curtain-short'); r('curtain-short-coffee',src='curtain-short',hex='A7896F',Lg=1.); r('toy-bear'); r('toy-bunny'); r('seagrass-38'); r('hyacinth-taper-bin',vs=1.18); r('macrame-runner'); r('lead-sheet')
r('cane-stool',vs=1.08); r('scallop-sconce'); r('scallop-pair','pair',src='scallop-sconce'); r('goose-opal-2'); r('goose-opal-pair','pair',src='goose-opal-2'); r('desk-lamp-3balls',vs=.94)
r('oval-lantern',pend=True,vs=.82); r('straw-dome-2',pend=True,vs=.86,rows=[0,1,.3,1.06,.55,1.05,.75,1,1,.86]); r('terracotta-pot'); r('pine-pegs'); r('ovoid-whitewash','grey',hex='DDD6C6',Lg=.8)
r('round-pump-black',hs=1.16); r('round-pump-greige',hs=1.14,hex='A8987E',Lg=.4); r('octagon-tray'); r('green-waffle-shower'); r('brown-waffle-shower',src='green-waffle-shower',hex='4A3630',Lg=1.); r('flat-pad',hex='C2B696',Lg=.5); r('flat-pad-lightgrey',src='flat-pad',hex='C0BCAE',Lg=.8)
r('faceted-cup',src='faceted-cup-3d'); r('arch-bottle','grey',hex='E9E4DA',Lg=.8); r('spiral-disc-red',hex='AF7A69',Lg=.6); r('spiral-disc'); r('footed-round-dish'); r('walnut-oval-27'); r('bamboo-pump'); r('sage-runner'); r('beige-runner')
r('milk-jug','grey',hex='EFECE5',Lg=.8); r('bead-jug'); r('two-ear','grey',hex='E6DFD0',Lg=.8); r('folded-vase','grey',hex='EFEAE0',Lg=.8); r('wavy-vase','grey',hex='E1D7CE',Lg=.9,hs=1.1); r('black-bottle'); r('white-bottle','grey',hex='EBE8E2',Lg=.8); r('black-tall'); r('ivory-tall','grey',hex='E9E5DD',Lg=.8); r('black-ribbed-24'); r('french-vase','grey',hex='ECEAE4',Lg=.8); r('white-amphora','grey',hex='E8E2D6',Lg=.8)
r('rust-cone-bowl'); r('footed-relief-bowl','grey',hex='F0EBE1',Lg=.8); r('light-wood-bowl',hex='C98F56',Lg=.3); r('acacia-bowl'); r('chambersticks'); r('speckled-dish','grey',hex='D6D2C8',Lg=.7); r('glaze-dish-black'); r('glaze-dish-ring'); r('ring-chamberstick','grey',hex='EADFD3',Lg=.8); r('pedestal-trays','grey',gain=1.15)
r('hole-board',hs=1.08); r('ring-board',hex='8A4F30',Lg=.3); r('crank-mills'); r('green-cruet-set'); r('seagrass-32'); r('jute-box',hex='CDB992',Lg=.5); r('diatomite-cup','grey',hex='E2D3C6',Lg=.8); r('charcoal-shower'); r('curtain-ruffle'); r('curtain-braid'); r('curtain-diamond'); r('plaid-green'); r('rattan-cup',hex='A9713F',Lg=.3); r('bow-shade-2'); r('swing-globe-2'); r('scalloped-board')
r('beech-slot-post'); r('hyacinth-round-bin'); r('cane-crates'); r('chip-baskets'); r('crochet-runner'); r('grass-shade',pend=True); r('relief-jug','grey',hex='EDE4CF',Lg=.7); r('ikebana-pebble'); r('rimmed-plate','grey',hex='D8CFC2',Lg=.8); r('footed-tray'); r('walnut-tray-25')
for i in ('veneer-bin','hyacinth-box','wood-crate','felt-bucket','black-ceramic-cup','walnut-ring','patchwork-cord','chenille-flange','wide-cord-green','hemp-throw','chenille-slipcover','triangle-runner','drum-floor-lamp','macrame-wall','walnut-bin','planter-red-2','pouf-gray-2','openwork-turmeric'): r(i)
r('oak-drum',pend=True); r('white-cup','grey',hex='F1EFEA',Lg=.8); r('boucle-cream','grey',hex='EAE3D3',Lg=.8)
for i,src,cs in (('lumbar','lumbar-linen',dict(apricot='E6C2A6',pink='D0ABAB',ivory='EAE5DA',red='93403A')),('pillow','pillow-linen',dict(red='93403A',haygreen='767058')),('towel2','towel-pair',dict(linen='C4BBB0',terra='A4503A',moss='66673C')),('towel1','towel-one',dict(terra='A4503A',moss='66673C')),
   ('runner','linen-runner',dict(darkgrey='6E6C73',lightgrey='BCB7B2',linen='C9BEA6',moss='5F6A48',olive='6B5F2E',sage='8F8A64',white='E3E1DC'))):
    for n,h in cs.items(): r(f'{i}-{n}','grey',src=src,hex=h,Lg=1.,cl=25 if i in('pillow','towel2') else 0)
r('halfshade-lightgray','grey',hex='C4C2B9',Lg=.8); r('rope-lightgrey','flat',src='rope-basket',hex='A9A9AD',Lg=.8); r('rope-darkgrey','flat',src='rope-basket',hex='4C4D51',Lg=1.)
for i,h,l in (('walnut-tray-25','6B4530',.3),('wood-crate','BD946C',.3),('patchwork-cord','868B6C',.6),('chenille-flange','7E805C',.8),('wide-cord-green','9FA79E',.4),('hemp-throw','B4C3AE',.4),('pine-pegs','C7A26B',.5),('chenille-slipcover','C3AF9A',.5),('triangle-runner','B39B7C',.4)): R[i][1].update(hex=h,Lg=l)
WA=[560,580,905,430,918,470,921,510,911,530,919,560,900,580,862,620,810,664,760,708,710,750,672,781,660,784,640,778,560,755]
for i in ('waffle-white','waffle-beige','waffle-pink'): pass
R['scallop-sconce'][1]['flip']=True; R['goose-opal-2'][1]['flip']=True; R['toy-bear'][1].update(hex='DECDBD',Lg=.6)
R['speckled-dish'][1]['vs']=.84; R['hyacinth-box'][1].update(hex='BB9468',Lg=.4); R['openwork-turmeric'][1].update(hex='C3A040',Lg=.4); R['walnut-bin'][1].update(rows=[0,1,.15,1,1,.92]); R['flat-pad-lightgrey'][1]['hex']='BDB8A8'
for i in 'macrame-runner hole-board ring-board green-cruet-set jute-box bow-shade-2 swing-globe-2 beech-slot-post wood-crate felt-bucket walnut-ring patchwork-cord chenille-flange wide-cord-green chenille-slipcover'.split(): R[i][1]['flip']=True
for i,h,l in (('hyacinth-round-bin','DDB888',.4),('chip-baskets','C98F52',.4)): R[i][1].update(hex=h,Lg=l)
R['toy-bear'][1]['seg']=0; R['wood-crate'][1].update(nofill=1,ab=.45); R['pine-pegs'][1]['bg']=[0,.785,1,.845,1,1,0,1]; R['beige-runner'][1]['seg']=0
for i in ('round-pump-black',): R[i][1]['flip']=True
import ex
DROP={'x-grid-white2','x-openwork-turmeric','x-walnut-bin','x-halfshade-gray','x-lumbar-apricot','x-lumbar-pink','x-lumbar-ivory','x-lumbar-red','x-towel2-linen','x-towel1-moss','x-towel1-terra','x-towel2-terra','x-towel2-moss','x-hay-green','x-pillow-red','x-planter-red','x-pouf-gray','x-rope-darkgrey','x-rope-lightgrey'}|{x for x in ex.E if x.startswith('x-runner')}
FL={'x-gauze-yellow','x-rib-drum','x-orange-hopsack','x-beech-l','x-dowel-ledge','x-beam-ball','x-branch-ball','x-hemp-tiers','x-wale-green','x-egg-board','x-globe-disc','x-pleat-walnut','x-tulip'}
for i,(k,n,kw) in ex.E.items():
    if i in DROP: continue
    kw=dict(kw); 
    if i in FL: kw['flip']=True
    r(i,'ex',file=n,**kw)
R['x-waffle-butter'][1].update(hex='E4D9BA',Lg=.3); R['x-straight-shell'][1].update(fill=.64); R['x-rope-lantern'][1].update(ex=[.515,0,.56,0,.56,.2,.515,.2]); R['x-oval-ring'][1].update(clean=60); R['x-gauze-yellow'][1].update(hex='E6DAAE',Lg=.5); R['x-gauze-gray'][1].update(hex='C4C3C0',Lg=.3); R['x-dowel-ledge'][1].update(hex='E3CDA4',Lg=.3); R['curtain-diamond'][1].update(flip=False)
for a,b in (('x-rib-drum-pair','x-rib-drum'),('x-beech-l-pair','x-beech-l'),('x-dowel-ledge-pair','x-dowel-ledge')): r(a,'pair',src=b)
R['x-dowel-ledge-pair'][1].update(stack=True)
def raw(n): 
    return S+f'raw/{n}-t2.png' if os.path.exists(S+f'raw/{n}-t2.png') else S+f'raw/{n}.png'
def do(i):
    import flat,grey,pair
    t,k=R[i]; k=dict(k)
    if t=='pair': return pair.pair(i,k.pop('src'),**k)
    if t=='ex': return flat.run(i,src=ex.f(k.pop('file'))[0],**k)
    s=raw(k.pop('src',i)); 
    if not os.path.exists(s): print('no raw',i); return
    if i=='gauze-khaki': return flat.run(i,src=ex.f('bedspread-cj-muslin-grid-gauze-sage-160x220--white')[0],hex='C9B59C',Lg=1.,ex=[.635,.735,.72,.665,.845,.53,.95,.5,.95,.85,.55,.85,.60,.745])
    return (flat.run if t=='flat' else grey.run_grey)(i,src=s,**k)
if __name__=='__main__':
    force='-f' in sys.argv; ids=[a for a in sys.argv[1:] if a!='-f'] or list(R)
    for i in ids:
        if not force and os.path.exists(S+f'out/{i}.done'): continue
        try:
            q=do(i)
            if q: open(S+f'out/{i}.done','w').write('1')
        except Exception as e: print('ERR',i,type(e).__name__,e,flush=True)
