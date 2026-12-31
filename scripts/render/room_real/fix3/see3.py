from b3 import *
M1=json.load(open(A+'manifest.json'))
def g(M,s,p): 
  o=[o for o in M['frames']['mb1']['slots'][s]['options'] if p in o['product']][0];return {t:full(o[t],255 if t=='dark' else 0) for t in('object','dark','light') if t in o}
f=lambda x:x[...,:3]*(x[...,3:]/255)+np.float32([255,0,255])*(1-x[...,3:]/255)
a=g(M1,'magazine-holder','mag');b=g(MAN,'magazine-holder','mag');pl=g(MAN,'planter','belly');p0=g(M1,'planter','belly')
bx=(2310,1225,2490,1400)
show('q4.jpg',f(a['object']),f(b['object']),f(p0['object']),f(pl['object']),V3['mb1'],comp('mb1'),box=bx,z=4,cols=3)
show('q5.jpg',b['dark'][...,:3],b['light'][...,:3]*3,a['dark'][...,:3],a['light'][...,:3]*3,comp('mb1',{'planter':'tall'}),pl['dark'][...,:3],box=bx,z=4,cols=3)
