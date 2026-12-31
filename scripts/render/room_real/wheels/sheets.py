"""x2 sheet per view from the written files: every option on the default room"""
from view import *
root=A;M=json.load(open(root+'manifest.json'))
for v in('mb0','mb1'):
  T=[]
  for s,w in M['frames'][v]['slots'].items():
    bx=[(o['object']['x'],o['object']['y'],o['object']['x']+o['object']['w'],o['object']['y']+o['object']['h']) for o in w['options'] if 'object' in o];x0,y0=min(b[0] for b in bx),min(b[1] for b in bx);x1,y1=max(b[2] for b in bx),max(b[3] for b in bx)
    if s=='bedside-sconces': x0=1820 if v=='mb1' else 1920;x1=x0+260;
    m=30;x0,y0,x1,y1=max(0,x0-m),max(0,y0-m),min(W,x1+m),min(H,y1+m)
    for o in w['options']:
      i=pic(M,v,{s:o['product']},root)[y0:y1,x0:x1];z=min(2,560/i.shape[1],420/i.shape[0]);i=cv2.resize(i,None,fx=z,fy=z,interpolation=2 if z>1 else 3);c=np.full((450,570,3),255,np.uint8);c[22:22+i.shape[0],4:4+i.shape[1]]=i;cv2.putText(c,f"{s}: {o['product'][:44]}{' *' if o['product']==w['default'] else ''} x{z:.1f}",(4,15),0,.4,(0,0,0),1);T.append(c)
  while len(T)%6:T.append(np.full_like(T[0],255))
  cv2.imwrite(root+f'x2-sheet-{v}.jpg',np.vstack([np.hstack(T[k:k+6]) for k in range(0,len(T),6)]),[1,88])
