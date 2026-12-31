import sys;R='/home/user/homedesign-app/';sys.path.insert(0,R+'scripts/render/room_whole')
import json,cv2,numpy as np,importlib.util
sp=importlib.util.spec_from_file_location('xp',R+'scripts/render/room_whole/export.py');X=importlib.util.module_from_spec(sp);sp.loader.exec_module(X)
A=R+'assets/renders/room-real-boho-master-2026-12-31/';S='/tmp/claude-0/s/413234451779/scratchpad/fb170e/';M=json.load(open(A+'manifest--v3.json'))
def pick(v,s,q): return [o['product'] for o in M['frames'][v]['slots'][s]['options'] if q in o['product']][0]
def pic(v,**k): return X.picture(A,M,v,{s.replace('_','-'):pick(v,s.replace('_','-'),q) for s,q in k.items()})
if __name__=='__main__':
  import glob,os
  for v in('mb0','mb1'):
    p=pic(v);r=cv2.imread(A+v+'--v3.png');d=np.abs(p.astype(int)-r).max(2);print(v,'files vs v3 >12',(d>12).sum(),'mean',d.mean().round(3));cv2.imwrite(S+f'def2-{v}.png',p)
    n,l,s,_=cv2.connectedComponentsWithStats(cv2.dilate(np.uint8(d>25),np.ones((25,25))));print(sorted([(int((d[l==i]>25).sum()),*[int(x) for x in s[i][:4]]) for i in range(1,n)],reverse=True)[:6])
    for w in M['frames'][v]['slots'].values():
      for o in w['options']:
        for t in('object','dark','light'):
          if t in o: i=cv2.imread(A+o[t]['file'],-1);assert i is not None and i.shape[:2]==(o[t]['h'],o[t]['w']),o
