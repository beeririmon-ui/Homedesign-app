"""FB170d: every fix, in order; then pub.py writes files + manifest--v2.json"""
from opt import *
import cush,sm
def build():
  for v in('mb0','mb1'): cush.run(v)
  cush.wedge();pin();rat()
  green('mb1');mb1rest();plate('mb1');green('mb0');plate('mb0')
  for v in('mb0','mb1'):
    for p in('linen','muslin'): fix(v,p)
  sm.waf();sm.tray();sm.curt();redrawn();rack();sun()
if __name__=='__main__':
  build();import pub;pub.go(ED,PL,MAN)
  for v in('mb0','mb1'):
    v3=fr(A+v+'--v3.png');d=np.abs(comp(v)-v3).max(2);E_=dict(ED);P_=dict(PL);ED.clear();PL.clear();d0=np.abs(comp(v)-v3).max(2);ED.update(E_);PL.update(P_);print(v,'now >2.4 >6 >12 >25',[int((d>t).sum()) for t in(2.4,6,12,25)],'was',[int((d0>t).sum()) for t in(2.4,6,12,25)]);wr(f'dd-{v}.png',d*6)
