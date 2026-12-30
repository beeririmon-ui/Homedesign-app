from refs import *;import atlas as A,json,os
PL={f:load(f'{f}-plate.png') for f in('mb0','mb1')};E1W={f:load(f'{f}-e1w.png') for f in('mb0','mb1')};BED={f:load(f'{f}-bed1.png') for f in('mb0','mb1')};P={f:load(f+'.png') for f in('mb0','mb1')}
COMPACT={'sill-vase','nightstand-vase','pouf','candle-holders','framed-art','trinket-dish','planter','nightstand-tray'}
def clean(a,s):
    if s not in COMPACT: return a
    ys,xs=np.where(a[...,3]>40);x0,x1,y0,y1=max(0,xs.min()-25),xs.max()+25,max(0,ys.min()-25),ys.max()+25;c=a[y0:y1,x0:x1];al=c[...,3:]/255
    p=isnet(c[...,:3]*al+(200 if s!='sill-vase' else 90)*(1-al));o=a.copy();o[y0:y1,x0:x1,3]*=np.clip((p-.35)/.3,0,1);return o
CL={}
def put(f,s,k,base): 
    if (f,s,k) not in CL: CL[f,s,k]=clean(layer(f,s,k),s)
    return collage(base,[CL[f,s,k]])
def go(name,cols,rows,cells):
    """cells: (key, canvas, cx, cy, w)"""
    C=[];rec=[]
    for key,im,cx,cy,w in cells: b=A.box(cx,cy,w,cols,rows);C.append((im,b));rec.append((key,b))
    cv2.imwrite(f'in-{name}.png',A.make(C,cols,rows));json.dump(dict(cols=cols,rows=rows,cells=rec),open(f'in-{name}.json','w'))
if __name__=='__main__':
    a,b='mb0','mb1'
    def sm(f,L): return [((f,s,k,t),put(f,s,k,E1W[f] if s in('nightstand-vase','trinket-dish') else PL[f]),cx,cy,w) for s,k,t,cx,cy,w in L]
    go('A',4,2,sm(a,[('bedside-sconces',1,'L',680,650,440),('bedside-sconces',1,'R',2060,650,440),('bedside-sconces',2,'L',690,650,440),('bedside-sconces',2,'R',2050,650,440),('sill-vase',1,'',250,830,380),('framed-art',1,'',1360,450,440),('framed-art',2,'',1358,400,640),('planter',1,'',2500,1240,430)]))
    v=put(a,'trinket-dish',1,put(a,'nightstand-vase',1,E1W[a]))
    go('B',4,2,sm(a,[('planter',2,'',2500,1240,430),('candle-holders',1,'',2060,930,320),('candle-holders',2,'',2060,900,320),('nightstand-tray',1,'',690,930,340)])+[((a,'nightstand-vase+trinket-dish',1,''),v,700,890,340)]+sm(a,[('trinket-dish',2,'',700,890,340)])+sm(b,[('pouf',1,'',1790,1260,520),('pouf',2,'',1790,1260,520)]))
    go('C',4,2,sm(b,[('bedside-sconces',1,'L',1040,650,340),('bedside-sconces',1,'R',1930,640,400),('bedside-sconces',2,'L',1040,640,340),('bedside-sconces',2,'R',1930,630,400),('sill-vase',1,'',515,700,320),('framed-art',1,'',1410,440,420),('framed-art',2,'',1415,360,560),('planter',1,'',2505,1250,430)]))
    go('D',4,2,sm(b,[('planter',2,'',2505,1270,430),('candle-holders',1,'',1900,880,300),('candle-holders',2,'',1900,840,300),('nightstand-tray',1,'',970,820,260),('nightstand-vase',1,'',975,780,260)])+[((b,'pillowcases',k,''),E1W[b],1410,760,680) for k in(0,1,2)])
    go('V',4,1,[((a,'curtains',1,''),E1W[a],300,700,600),((a,'curtains',2,''),put(a,'curtains',2,PL[a]),320,700,600),((b,'curtains',1,''),E1W[b],480,700,640),((b,'curtains',2,''),put(b,'curtains',2,PL[b]),560,700,640)])
    go('W0',2,2,[((a,'throw+pillowcases',2,''),E1W[a],1360,765,2700),((a,'throw+pillowcases',1,''),E1W[a],1360,765,2700),((a,'bedding',1,''),PL[a],1360,765,2700),((a,'bedding',2,''),PL[a],1360,765,2700)])
    go('W1',2,2,[((b,'throw',2,''),E1W[b],1360,765,2700),((b,'bench-throw',1,''),P[b],1360,765,2700),((b,'bedding',1,''),PL[b],1360,765,2700),((b,'bedding',2,''),PL[b],1360,765,2700)])
    for n,L in(('t0',[('WAFFLE BLANKET',ref(b,'bench-throw',1)),('BUTTON PILLOWCASE',ref(a,'pillowcases',2)[:, :310])]),):
        cv2.imwrite(f'ref-{n}.png',tiles(L,2))
