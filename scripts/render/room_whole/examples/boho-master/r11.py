from stack import *
O=load_all();N={}
k=('mb1','cushions',opt_id:=[o for (f,s,o) in O if f=='mb1' and s=='cushions' and 'rust' in o][0]);q=dict(O[k]);a=q['obj'].copy();n,l,s,_=cv2.connectedComponentsWithStats((a[...,3]>90).astype(np.uint8));m=1+s[1:,4].argmax();a[cv2.dilate((l==m).astype(np.uint8),np.ones((5,5)))==0]=0;q['obj']=a
if q['light'] is not None:q['light']=None
N[k]=q
k=[k for k in O if k[0]=='mb1' and k[1]=='throw' and 'clay' in k[2]][0];q=dict(O[k]);a=q['obj'].copy();L=cv2.cvtColor(a[...,:3].astype(np.float32)/255,cv2.COLOR_BGR2Lab);w=a[...,3]>200;good=w&(L[...,2]>4)&(L[...,0]>20);A,B=np.median(L[...,1][good]),np.median(L[...,2][good])
cool=np.clip((5-cv2.GaussianBlur(L[...,2],(0,0),1.5))/5,0,1);c=np.clip(L[...,0]/30,.35,1);L[...,1]+=cool*(A*c-L[...,1]);L[...,2]+=cool*(B*c-L[...,2]);a[...,:3]=(cv2.cvtColor(L,cv2.COLOR_Lab2BGR)*255).clip(0,255).round();q['obj']=a;N[k]=q;print(A,B,(cool[w]>.5).mean())
pickle.dump(N,open('o-w.pkl','wb'))
