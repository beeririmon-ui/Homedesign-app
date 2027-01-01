from go import *
O=R+'assets/renders/room-real-med-master-2027-01-01/';assert not os.path.exists(O+'mb0--v3.png')
im=cv2.imread(S+'p8.png');v2=cv2.imread(O+'mb0--v2.png');cv2.imwrite(O+'mb0--v3.png',im,[cv2.IMWRITE_PNG_COMPRESSION,9]);im=cv2.imread(O+'mb0--v3.png')
df=np.abs(im.astype(int)-v2).max(2);al=dict(towel_and_front_edge=[495,1020,2225,1240],curtain_foot=[355,1070,505,1270],table_corner=[495,960,560,1035],beside_tray=[760,938,830,1000]);z=np.zeros(df.shape,bool)
for q in al.values(): z[q[1]:q[3],q[0]:q[2]]=1
print('changed outside',int((df[~z]>0).sum()),'inside >2:',{k:int((df[q[1]:q[3],q[0]:q[2]]>2).sum()) for k,q in al.items()});Z=np.load(S+'mb0-masks.npz')
print('products touched (px >2)',{k:int(((df>2)&(Z[k]>200)).sum()) for k in Z.files if k not in('bed','throw')})
A=cv2.cvtColor(im.astype(np.float32)/255,cv2.COLOR_BGR2LAB)
bx=[(700,1080,820,1160),(1000,1070,1200,1160),(1400,1080,1600,1160),(1750,1060,1850,1120),(1950,1130,2080,1180)];col={}
for q in bx:
  p=A[q[1]:q[3],q[0]:q[2]].reshape(-1,3);c=p[p[:,1]<np.percentile(p[:,1],28)];r=p[p[:,1]>np.percentile(p[:,1],72)];col[str(list(q))]=dict(cream_Lab=np.median(c,0).round(1).tolist(),red_Lab=np.median(r,0).round(1).tolist())
print(json.dumps(col))
d=json.load(open(O+'manifest.json'));f=d['frames']['mb0'];f.update(picture='mb0--v3.png',replaces='mb0--v2.png',qa='docs/qa/med-master-mb0-qa-v2-2027-01-01.md',sheet='x2-sheet-mb0--v3.jpg')
f['changes_v3']=['R1 towel: cream stripes a* 5.2-6.0 (MB1 4.0-5.8), red stripes 4 lower; sun patch and tassels kept','R2 curtain foot: its own weave and folds from above run on','R3 second strip under the front edge of the towel replaced by duvet cloth with a thin contact shadow','R4 pale bit beside the tray, halo at the table corner']
f['towel_colour_v3']=col;f['diff_v3_to_v2']=dict(changed_only_inside=al,pixels_changed_outside=int((df[~z]>0).sum()))
for p in f['products']:
  if p['slot']=='throw': p['box']=[405,1029,2295,1219]
d['version']=5;d['status']='R1-R4 done in code, waits for the eye check of R1-R4';d['sha256']['mb0--v3']=hashlib.sha256(open(O+'mb0--v3.png','rb').read()).hexdigest();json.dump(d,open(O+'manifest.json','w'),indent=1,ensure_ascii=False)
b={'towel, left':[500,960,1300,1260],'towel, right':[1480,960,2280,1260],'curtain foot, table':[340,930,1140,1230],'front edge':[900,1040,1700,1340]};T=[]
for k,q in b.items():
  c=cv2.resize(im[q[1]:q[3],q[0]:q[2]],None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC);cv2.putText(c,k+' x2',(20,45),0,1.2,(0,0,0),6);cv2.putText(c,k+' x2',(20,45),0,1.2,(255,255,255),2);T.append(c)
cv2.imwrite(O+'x2-sheet-mb0--v3.jpg',np.vstack([np.hstack(T[:2]),np.hstack(T[2:])]),[1,86])
cv2.imwrite(S+'mb1-v2-and-mb0-v3.jpg',np.hstack([cv2.imread(O+'mb1--v2.png'),np.full((1530,24,3),255,np.uint8),im]),[1,91])
