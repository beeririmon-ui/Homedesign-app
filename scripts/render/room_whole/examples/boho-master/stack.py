from defs import *
def load_all():
    O={}
    for n in('small','textiles','fix_small','fix_bed0','fix_bed1','x_small','x_bed0','x_bed1','y_a','y_b','z','zz','zzz','w','y2','z2','lr','l0'): O.update(pickle.load(open(f'o-{n}.pkl','rb')))
    return O
def stack(O,f,ch=None,skip=()):
    ch=ch or {};im=PL[f].copy();L=[]
    for (g,s,o),q in O.items():
        if g!=f or s in skip: continue
        if s.startswith('fixed'): L.append((q['z'],s,q));continue
        w=M[f]['wheels'][s]['order'];d=ch.get(s,0);d=d if isinstance(d,str) else w[d]
        if o==d: L.append((q['z'],s,q))
    for z,s,q in sorted(L,key=lambda t:t[0]): over(im,q['box'][0],q['box'][1],q['obj'],q['dark'],q['light'])
    return im.clip(0,255).round().astype(np.uint8)
if __name__=='__main__':
    O=load_all()
    for f in('mb0','mb1'):
        for k in range(3): cv2.imwrite(f'st-{f}-{k}.png',stack(O,f,{s:min(k,len(w['order'])-1) for s,w in M[f]['wheels'].items()}))
