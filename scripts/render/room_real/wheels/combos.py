"""neighbour pairs, light neighbours first. writes pairs-*.jpg and pairs.json"""
from view import *
M=json.load(open(S+'pub/manifest.json'));o=lambda v,s:[r['product'] for r in M['frames'][v]['slots'][s]['options']];sh=lambda p:'-'.join(p.split('-')[-3:])[:22]
L=[]
def add(v,s1,s2,box,light): 
  for p in sorted(o(v,s2),key=lambda q:0 if any(t in q for t in light) else 1):
    for q in o(v,s1): L.append((v,s1,q,s2,p,box))
add('mb0','cushions','pillowcases',(1130,700,1640,960),['khaki','coconut']);add('mb1','cushions','pillowcases',(1100,650,1720,900),['khaki','coconut'])
add('mb0','throw','bedding',(360,960,1500,1500),['linen','gauze-cover']);add('mb1','throw','bedding',(250,880,1540,1500),['linen','gauze-cover'])
add('mb0','trinket-dish','nightstand-tray',(560,790,860,1030),['low-rim']);add('mb1','trinket-dish','nightstand-tray',(860,680,1100,860),['low-rim'])
add('mb0','nightstand-vase','nightstand-tray',(560,790,860,1030),['low-rim']);add('mb1','nightstand-vase','nightstand-tray',(860,680,1100,860),['low-rim'])
add('mb0','pouf','throw',(2050,1150,2720,1530),['linen']);add('mb1','pouf','bedding',(1380,1000,2100,1500),['linen'])
add('mb1','bench-throw','bedding',(180,1050,900,1530),['linen']);add('mb0','sill-vase','curtains',(0,560,460,1000),['pool']);add('mb1','sill-vase','curtains',(330,500,800,860),['pool'])
add('mb1','magazine-holder','planter',(2150,1020,2720,1530),['tall']);add('mb0','bedding','pillowcases',(880,740,1880,1040),['khaki']);add('mb1','bedding','pillowcases',(1040,670,1760,950),['khaki'])
if __name__=='__main__':
  G_={}
  for t in L:
    v,s1,p,s2,q,b=t;im=pic(M,v,{s1:p,s2:q});c=im[b[1]:b[3],b[0]:b[2]];z=min(620/c.shape[1],400/c.shape[0]) ;c=cv2.resize(c,None,fx=z,fy=z,interpolation=3 if z<1 else 2);cv2.putText(c,f'{sh(p)} | {sh(q)}',(4,14),0,.42,(0,255,255),1);G_.setdefault((v,s1,s2),[]).append(c)
  for k,(n,c) in enumerate(G_.items()): show(f'pairs-{k:02d}.jpg',*c,cols=4 if len(c)>6 else 3)
  json.dump([dict(view=t[0],a=[t[1],t[2]],b=[t[3],t[4]]) for t in L],open(S+'pairs.json','w'));print(len(L),list(enumerate(G_)))
