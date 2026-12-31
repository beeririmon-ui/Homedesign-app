from view import *
M=json.load(open((sys.argv[1] if len(sys.argv)>1 else S+'pub/')+'manifest.json'));root=sys.argv[1] if len(sys.argv)>1 else S+'pub/'
out={}
for v in('mb0','mb1'):
  d=pic(M,v,{},root);a=rd(A+v+'--v3.png');e=np.abs(d.astype(int)-a).max(2);far=np.ones((H,W),bool)
  for (f,s,o),q in pickle.load(open(S+f'def-{v}.pkl','rb')).items():
    x,y,X_,Y_=q['box'];m=np.zeros((H,W),np.uint8);m[y:Y_,x:X_]=q['obj'][...,3]>0;r=51 if s=='cushions' else 17;far&=~((cv2.dilate(m,np.ones((r,r)))-cv2.erode(m,np.ones((7,7))))>0)
  out[v]=dict(all_over2=int((e>2).sum()),all_over6=int((e>6).sum()),all_over12=int((e>12).sum()),off_seams_over2=int((e[far]>2).sum()),off_seams_over3=int((e[far]>3).sum()),off_seams_over6=int((e[far]>6).sum()),off_seams_max=int(e[far].max()),mean=round(float(e.mean()),3),p9995=float(np.percentile(e,99.95)));print(v,out[v])
json.dump(out,open(S+'diff.json','w'))
