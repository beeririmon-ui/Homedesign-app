"""FB170d: cut the redrawn items (matte + shade map); no moving, no resizing"""
from gen import *
import rw,subprocess
CL='candle-holders-cj-clay-low-pillar-9-5x7';PLN='planter-aliexpress-tall-natural-seagrass-planter-basket-with-rope';DI='trinket-dish-cj-reactive-glaze-oval-dish-9-suiyuan'
IT=[('mb0','candle-holders',CL,'x1-1.png',0,'c0',[(1965,952,2036,1012),(2075,952,2146,1012)],('candle-holders',)),
('mb1','candle-holders',CL,'x2-1.png',0,'c1',[(1810,865,1878,922),(1912,873,1980,931)],('candle-holders',)),
('mb1','planter',PLN,'x2-1.png',2,'pm',[(2425,1050,2650,1400)],('planter','magazine-holder')),
('mb1','trinket-dish',DI,'x1-1.png',2,'di',[(960,806,1016,840)],('trinket-dish',))]
def isn(crops):
  x=np.stack([(cv2.resize(c.clip(0,255).astype(np.uint8)[...,::-1],(1024,1024),interpolation=1).astype(np.float32)/255-.5).transpose(2,0,1) for c in crops]);np.save(S+'q.npy',x)
  subprocess.run(['python3.13',R+'scripts/render/room_real/wheels/seg13.py',C+'isnet.onnx',S+'q.npy',S+'qo.npy'],check=True);p=np.load(S+'qo.npy');return [cv2.resize((q-q.min())/(q.max()-q.min()+1e-6),c.shape[1::-1],interpolation=1) for q,c in zip(p,crops)]
def main():
  import pickle;O={};CC=[];MM=[]
  for v,s,p,res,i,ck,bx,off in IT:
    E=comp(v,off=off);b=CR[ck][1];o=atlas.back(cv2.imread(S+res),E.clip(0,255).astype(np.uint8),i,b,2,2,SZ).astype(np.float32);ex=np.zeros((H,W),bool)
    for z in bx: ex[z[1]-10:z[3]+12,z[0]-12:z[2]+26]=1
    e=rw.fit(E,o,b,ex=ex,m=0,thr=26,verbose=res+str(i));c=E.copy();c[b[1]:b[3],b[0]:b[2]]=e
    m=26 if s!='planter' else 30;r=[(z[0]-m,z[1]-m,z[2]+m,z[3]+m) for z in bx];CC+=[c[q[1]:q[3],q[0]:q[2]] for q in r];MM.append((v,s,p,E,c,r,bx))
  P=isn(CC);k=0
  for v,s,p,E,c,r,bx in MM:
    a=np.zeros((H,W),np.float32)
    for q in r: a[q[1]:q[3],q[0]:q[2]]=np.maximum(a[q[1]:q[3],q[0]:q[2]],P[k]);k+=1
    O[(v,s,p)]=(E,c,a,bx)
  pickle.dump(O,open(S+'cut.pkl','wb'))
  for j,((v,s,p),(E,c,a,bx)) in enumerate(O.items()):
    b=(bx[0][0]-40,bx[0][1]-40,bx[-1][2]+40,bx[-1][3]+40);a_=a[...,None];show(f'o{j}.jpg',c,c*a_+np.float32([255,0,255])*(1-a_),E,box=b,z=1.2 if s=='planter' else 3,cols=3 if s=='planter' else 1)
if __name__=='__main__': main()
