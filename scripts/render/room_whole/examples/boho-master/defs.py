from cutall import *
def opt_(f,s,k): return M[f]['wheels'][s]['order'][k]
def bx(seeds,lim=None,m=100):
    x0=min(s[0] for s in seeds)-m;y0=min(s[1] for s in seeds)-m;x1=max(s[2] for s in seeds)+m;y1=max(s[3] for s in seeds)+m
    l=lim or (0,0,W,H);return max(x0,l[0]),max(y0,l[1]),min(x1,l[2]),min(y1,l[3])
Z=dict(bedding=5,curtains=10,**{'sill-vase':15,'framed-art':12,'bedside-sconces':14,'candle-holders':20,'nightstand-tray':21,'planter':22,'pouf':40,'pillowcases':30,'cushions':36,'throw':34,'nightstand-vase':24,'trinket-dish':26,'bench-throw':38,'fixed-dish':26,'fixed-rack':45})
def go(f,s,k,src,Bg,seeds,m=100,opt=None,**kw):
    if isinstance(src,tuple): lim,C=cell(src[0],src[1],Bg if len(src)<3 else src[2])
    else: lim,C=None,src
    item(f,s,opt or (opt_(f,s,k) if s in M[f]['wheels'] else k),C,Bg,seeds,bx(seeds,lim,m),z=Z[s],**kw)
def two(f,s,k,srcs,Bg,sd,**kw):
    for i in(0,1): go(f,s,k,srcs[i],Bg,[sd[i]],opt='#%d'%i,**kw)
    merge(f,s,opt_(f,s,k),['#0','#1'])
E0,E1=E1W['mb0'],E1W['mb1'];p0,p1=PL['mb0'],PL['mb1']
