from go import *
O=R+'assets/renders/room-real-med-master-2027-01-01/'
def P(q,f=0):
  z=np.zeros((1530,2720),np.uint8);cv2.fillPoly(z,[np.int32(q)],255);z=z.astype(np.float32)/255;return cv2.GaussianBlur(z,(0,0),f) if f else z
m=cv2.imread(O+'mb1--v2.png')
# window: tone of the wood as in MB1, before it goes back
g=cv2.imread(S+'MB0-shutter-1.png');A=cv2.cvtColor(g.astype(np.float32)/255,cv2.COLOR_BGR2LAB);M=cv2.cvtColor(m.astype(np.float32)/255,cv2.COLOR_BGR2LAB)[300:640,650:755].reshape(-1,3);k=2048/1932.
z=np.zeros(g.shape[:2],np.uint8);cv2.fillPoly(z,[np.int32(np.float32([(298,362),(706,346),(722,350),(722,1714),(300,1706)])*k)],255);ref=cv2.resize(cv2.imread(S+'w1in.png')[60:990,0:930],(2048,2048),interpolation=cv2.INTER_CUBIC);RL=cv2.cvtColor(ref.astype(np.float32)/255,cv2.COLOR_BGR2LAB);jm=cv2.resize(np.load(S+'jm.npy').astype(np.float32)[60:990,0:930],(2048,2048),interpolation=cv2.INTER_CUBIC).clip(0,1);mk=(z>0).astype(np.float32)*(1-jm);nr=cv2.GaussianBlur(mk,(0,0),22)+1e-3;s=cv2.GaussianBlur((z>0).astype(np.float32)*(1-jm),(0,0),1.2);s*=cv2.GaussianBlur(((A[...,2]>10)|(jm<.02)).astype(np.float32),(0,0),1)
for i in range(3): d=cv2.GaussianBlur((RL[...,i]-A[...,i])*mk,(0,0),22)/nr;d=np.where(nr>.05,d,np.median((RL[...,i]-A[...,i])[mk>.5]));A[...,i]+=d*s*(.75 if i==0 else .92)
cv2.imwrite(S+'shutter-t.png',(cv2.cvtColor(A,cv2.COLOR_LAB2BGR)*255).clip(0,255).astype(np.uint8))
back(S+'w1in.png',[0,60,930,990],S+'shutter-t.png',S+'p1.png',[[(-60,130),(20,130),(170,212),(360,212),(366,905),(300,922),(200,930),(-60,975)]],f=6)
n=cv2.imread(O+'mb0.png').astype(np.float32);w=cv2.imread(S+'p1.png').astype(np.float32);q=P([(-60,125),(20,125),(170,207),(364,207),(370,908),(300,926),(200,934),(-60,980)],3)[...,None];n=n*(1-q)+w*q
# bed from take 1; beside it the floor, wall, curtain of mb0 and, where the old cloth lay, the repaired ground
cv2.imwrite(S+'p2.png',n.astype(np.uint8));bi=cv2.imread(S+'b1in.png').astype(np.float32);cz=P([(360,1192),(440,1138),(508,1086),(508,1175),(440,1235),(360,1275)],2.5)[...,None];nb=n*(1-cz)+np.roll(n,76,0)*cz
cv2.imwrite(S+'b1m.png',nb.clip(0,255).astype(np.uint8))
SIL=[(686,1034),(556,1126),(382,1248),(258,1340),(206,1386),(178,1430),(168,1480),(166,1560),(2554,1560),(2552,1480),(2542,1430),(2514,1386),(2462,1340),(2338,1248),(2164,1126),(2034,1034),(1950,1024),(1400,1026),(760,1026)]
if __name__=='__main__':
  back(S+'b1in.png',[0,364,2720,1530],S+'MB0-bed-edge-'+(sys.argv[1] if len(sys.argv)>1 else '1')+'.png',S+'p3.png',[SIL],f=3)
  k=P(SIL,1.6)[...,None];o=nb*(1-k)+cv2.imread(S+'p3.png').astype(np.float32)*k;cv2.imwrite(S+'p4.png',o.clip(0,255).astype(np.uint8));cv2.imwrite(S+'v2.jpg',o.clip(0,255).astype(np.uint8),[1,92])
