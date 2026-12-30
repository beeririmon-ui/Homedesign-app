from stack import *
import export as X,shutil
R='/home/user/homedesign-app/';D=R+'assets/renders/room-whole-boho-master-2026-12-30'
O=load_all();man=dict(id='room-whole-boho-master-2026-12-30',approval='FB169, FB153',canvas=[2720,1530],position='pixels from the top left of the canvas',
 compose='plate; then per slot from low z to high z: 1. dark (multiply), 2. light (color-dodge: below/(1-light)), 3. object (normal, straight alpha). An option with in_plate:true needs no files.',frames={})
for f in('mb0','mb1'):
    W_=M[f]['wheels'];order={s:list(w['order']) for s,w in W_.items()};order['cushions']=list(M['mb0']['wheels']['cushions']['order']) if f=='mb0' else [M['mb0']['wheels']['cushions']['order'][i] for i in(0,3,1,2)]
    cards={o:w['sets'][o]['products'][0]['card_id'] for g in M for w in M[g]['wheels'].values() for o in w['order']}
    cv2.imwrite(f'{D}/plate-{f}.png',cv2.imread(f'{f}-plate.png'))
    OO={((f,'magazine-holder' if s=='fixed-rack' else 'trinket-dish','magazine-holder' if s=='fixed-rack' else order_d) if s.startswith('fixed') else (g,s,o)):q for (g,s,o),q in O.items() if g==f for order_d in [M['mb0']['wheels']['trinket-dish']['order'][0]]}
    rows=X.write(OO,f,D,order,cards,fixed=('magazine-holder','trinket-dish') if f=='mb1' else ('magazine-holder',))
    for s,r in rows.items(): r['default']=order[s][0] if s in order else r['options'][0]['product']
    rows['bedding']['options'].insert(0,dict(product=order['bedding'][0],card_id=cards[order['bedding'][0]],in_plate=True))
    man['frames'][f]=dict(plate=f'plate-{f}.png',picture=f'{f}--v2.png',slots=rows)
json.dump(man,open(D+'/manifest.json','w'),indent=1)
for f in man['frames']: 
    p=X.picture(D,man,f);cv2.imwrite(f'{D}/{f}--v2.png',p);d=np.abs(p.astype(int)-stack(O,f)).max(2);print(f,'export vs work max',d.max(),'mean',d.mean().round(3),{s:len(r['options']) for s,r in man['frames'][f]['slots'].items()})
