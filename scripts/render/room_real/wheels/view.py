"""rooms of choices from the written files. view.py k -> pictures"""
import sys;from pub import *
SH={'cush':'cushions','pil':'pillowcases'}
def pic(M,v,ch,root=S+'pub/'): return X.picture(root,M,v,{k:o for k,o in ch.items() if k in M['frames'][v]['slots'] and any(r['product']==o for r in M['frames'][v]['slots'][k]['options'])})
def nth(M,n):   # n-th non default option of every slot
  c={}
  for v in('mb0','mb1'):
    for s,w in M['frames'][v]['slots'].items():
      o=[r['product'] for r in w['options'] if r['product']!=w['default']]
      if o: c.setdefault(s,o[n%len(o)])
  return c
if __name__=='__main__':
  M=json.load(open(S+'pub/manifest.json'));I=[]
  for n in range(int(sys.argv[1]),int(sys.argv[2])):
    c=nth(M,n)
    for v in('mb0','mb1'): i=pic(M,v,c);wr(f'room-{n}-{v}.png',i)
    show(f'room-{n}.jpg',*[cv2.resize(rd(f'room-{n}-{v}.png'),None,fx=.7,fy=.7,interpolation=3) for v in('mb0','mb1')],cols=1)
