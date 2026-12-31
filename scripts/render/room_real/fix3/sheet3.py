import chk3 as c3,json,cv2,numpy as np
A,S=c3.A,c3.S;M3=c3.M;M2=json.load(open(A+'manifest--v2.json'))
def pic(M,v,**k): c3.M=M;return c3.pic(v,**k)
ROW=[('1  MB0 avocado cushion (default), red pillowcases','mb0',{},(1190,765,1570,945)),('1  same, light pillowcases','mb0',dict(pillowcases='khaki'),(1190,765,1570,945)),('2  MB1 magazine rack (default)','mb1',{},(2190,1215,2500,1410)),('3  MB0 linen gauze blanket, left part','mb0',dict(throw='linen'),(380,1010,860,1330)),('3  same, light duvet, pouf side','mb0',dict(throw='linen',bedding='washed'),(2080,1130,2460,1460)),('4  MB0 light duvet beside the default pouf','mb0',dict(bedding='washed'),(2180,1240,2480,1530))]
R_=[]
for t,v,k,b in ROW:
  a,z=[cv2.resize(pic(M,v,**k)[b[1]:b[3],b[0]:b[2]],None,fx=2,fy=2,interpolation=2) for M in(M2,M3)];W=980;pad=lambda i:cv2.copyMakeBorder(i,0,0,0,W-i.shape[1],0,value=(255,)*3)
  h=np.full((44,2*W,3),255,np.uint8);cv2.putText(h,t+'  -  before (v2)',(8,30),0,.8,(0,0,0),2);cv2.putText(h,'after (v3)',(W+8,30),0,.8,(0,0,0),2);R_+=[h,np.hstack([pad(a),pad(z)])]
cv2.imwrite(A+'fix3-before-after-x2.jpg',np.vstack(R_),[1,90])
b=(1190,700,1570,945);T=[pic(M,'mb0',cushions=c,pillowcases=p)[b[1]:b[3],b[0]:b[2]] for p in('rust','khaki') for c in('jute','rust-orange','linen') for M in(M2,M3)]
cv2.imwrite(S+'w1.jpg',np.vstack([np.hstack(T[i:i+6]) for i in(0,6)]))
b=(1980,1080,2720,1530);T=[pic(M3,'mb0',pouf=p,throw=t,bedding=d)[b[1]:b[3],b[0]:b[2]] for p,t,d in(('knit','muslin','gauze'),('rattan','muslin','washed'),('knit','linen','500672'),('rattan','linen','gauze'))];cv2.imwrite(S+'w2.jpg',np.vstack([np.hstack(T[:2]),np.hstack(T[2:])]))
cv2.imwrite(S+'w3.jpg',cv2.resize(pic(M3,'mb0',throw='linen',bedding='gauze',pillowcases='coconut'),None,fx=.7,fy=.7,interpolation=3))
cv2.imwrite(S+'w4.png',pic(M3,'mb0')[760:1530,360:2720]);cv2.imwrite(S+'w5.png',pic(M3,'mb1')[1050:1530,1700:2720])
b=(1180,1160,2000,1360);cv2.imwrite(S+'w6.jpg',np.vstack([pic(M3,'mb0',throw='linen',bedding=d)[b[1]:b[3],b[0]:b[2]] for d in('500672','washed')]))
