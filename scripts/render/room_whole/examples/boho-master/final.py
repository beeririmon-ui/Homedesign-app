from combo import *
from zoom import ZB
for f in('mb0','mb1'):
    R=[]
    for s,b in ZB[f].items():
        w=man['frames'][f]['slots'][s]['options'];T=[]
        for r in w:
            q=X.picture(D,man,f,{s:r['product']})[b[1]:b[3],b[0]:b[2]];k=min(2,1000/q.shape[1],620/q.shape[0]) if s not in('throw','bedding','bench-throw') else 1000/q.shape[1];T.append(cv2.resize(q,None,fx=k,fy=k,interpolation=2 if k>1 else 3))
        T=[t for t in T];W_=sum(t.shape[1]+8 for t in T);h=T[0].shape[0];row=np.full((h+30,4040,3),255,np.uint8);x=0
        for t,r in zip(T,w):
            if x+t.shape[1]>4040:break
            row[:h,x:x+t.shape[1]]=t;cv2.putText(row,f"{s}: {r['product']}"[:max(20,t.shape[1]//11)],(x+4,h+22),0,.55,(0,0,0),1,cv2.LINE_AA);x+=t.shape[1]+8
        R.append(row)
    v=np.vstack(R);cv2.imwrite(f'{D}/x2-sheet-{f}.jpg',v,[1,86]);cv2.imwrite(f'v{f}.jpg',cv2.resize(v,None,fx=.42,fy=.42,interpolation=3));print(v.shape)
