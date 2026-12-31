from b3 import *
import pickle
E_,P_=pickle.load(open(S+'fix.pkl','rb'));ED.update(E_);PL.update(P_)
f=lambda x:x[...,:3]*(x[...,3:]/255)+np.float32([255,0,255])*(1-x[...,3:]/255)
L=layers('mb0','throw','linen')['object'];G_=layers('mb0','throw','green')['object'];w=layers('mb0','bedding','washed')['object']
show('y1.jpg',f(L),f(G_),f(w),PL['mb0'],fr(A+'plate-mb0--v2.png'),f(layers('mb0','pouf','cognac')['object']),box=(2220,1240,2350,1400),z=4.5,cols=3)
print(LAB(L[...,:3])[1335,2296:2322].round(0).tolist(),L[1335,2296:2322,3])
