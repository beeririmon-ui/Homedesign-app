from go import *
g=cv2.resize(cv2.imread(S+'union-1.png'),(2720,1530),interpolation=cv2.INTER_AREA).astype(np.float32);M=np.float32([[1.001,0,.062],[0,1.009,-5.988]])
u=cv2.warpAffine(g,M,(2720,1530),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REFLECT);a=cv2.imread(S+'s11.png').astype(np.float32)
# the union keeps the room's own tone
r=(cv2.GaussianBlur(a,(0,0),90)+3)/(cv2.GaussianBlur(u,(0,0),90)+3);u*=np.clip(r,.9,1.1)
p=np.zeros((1530,2720),np.uint8)
for q in [[(865,425),(1400,440),(1400,636),(865,636)],[(1560,460),(1700,380),(2010,370),(2060,420),(2240,590),(1960,605),(1960,636),(1560,636)],  # lamps, shelf vases
 [(610,640),(725,640),(725,790),(610,790)],[(755,80),(905,110),(905,905),(745,910)],[(890,720),(1092,720),(1092,870),(856,870),(856,838)],                # jar, curtain, tray
 [(1755,760),(2010,760),(2010,945),(1740,930)],[(1080,700),(1725,725),(1700,945),(1070,890)],[(440,960),(870,870),(1120,880),(1560,960),(1600,1100),(1250,1260),(1190,1180),(900,1060),(440,970)]]: cv2.fillPoly(p,[np.int32(q)],255)
k=cv2.GaussianBlur(p,(0,0),14).astype(np.float32);k[:,:]/=255;k[:14]=1;k[-14:]=1;k=cv2.GaussianBlur(k,(0,0),5)[...,None];o=u*(1-k)+a*k
L=cv2.cvtColor((o.clip(0,255)/255).astype(np.float32),cv2.COLOR_BGR2LAB);print('wall',[np.median(L[900:1000,2310:2390,i]) for i in range(3)])
ab=np.array([np.median(L[900:1000,2310:2390,i]) for i in(1,2)])
w=np.zeros((1530,2720),np.uint8);cv2.fillPoly(w,[np.int32([(2100,1020),(2440,1020),(2440,1180),(2420,1235),(2100,1215)])],1)
m=((w>0)&(L[...,0]>25)&(L[...,1]>ab[0]+2)&(L[...,1]<13)&(L[...,2]<16)).astype(np.uint8);m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3)));mf=cv2.GaussianBlur(m.astype(np.float32),(0,0),1.5)*.8
for i in(1,2): L[...,i]+=(ab[i-1]+(1 if i==2 else .5)-L[...,i])*mf
# one soft plaster tone beside the table, without the upright pale seam
z=np.zeros((1530,2720),np.float32);z[850:1180,2000:2440]=1;ok=((z>0)&(L[...,0]>32)&(np.abs(L[...,1])<12)).astype(np.float32);cv2.rectangle(ok,(2082,800),(2102,1260),0,-1);ok[950:,:2026]=0;ok=cv2.erode(ok,np.ones((3,3)))
def nb(s): return cv2.GaussianBlur(L[...,0]*ok,(0,0),s)/(cv2.GaussianBlur(ok,(0,0),s)+1e-4)
zz=np.zeros_like(z);zz[870:915,2026:2080]=1;L[...,0]+=(nb(28)-nb(6))*cv2.GaussianBlur(zz,(0,0),8)*ok
bk=np.zeros((1530,2720),np.uint8);cv2.fillPoly(bk,[np.int32([(2216,1096),(2342,1107),(2357,1120),(2340,1249),(2204,1229)])],1);bm=((bk>0)&(L[...,0]>45)&(L[...,2]<14)).astype(np.float32);bm=cv2.GaussianBlur(bm,(0,0),1)*(bk>0);L[...,1]+=1.6*bm;L[...,2]+=3.5*bm
o=(cv2.cvtColor(L,cv2.COLOR_LAB2BGR)*255).clip(0,255).round().astype(np.uint8);cv2.imwrite(S+'s12.png',o)
cv2.imwrite(S+'v.png',cv2.resize(o[780:1320,1940:2720],None,fx=2,fy=2,interpolation=3));cv2.imwrite(S+'v2.jpg',o,[1,93]);cv2.imwrite(S+'v3.png',cv2.resize(o[60:640,800:1700],None,fx=1.7,fy=1.7,interpolation=3))

im=lambda b,z=2:cv2.resize(o[b[1]:b[3],b[0]:b[2]],None,fx=z,fy=z,interpolation=3)
cv2.imwrite(S+'x1.png',im([560,560,1360,1010]));cv2.imwrite(S+'x2.png',im([1640,620,2440,1070]));cv2.imwrite(S+'x3.png',im([1940,980,2720,1419]));cv2.imwrite(S+'x4.png',im([240,880,1240,1530],1.6));cv2.imwrite(S+'x5.png',im([1000,660,1800,1110]))
