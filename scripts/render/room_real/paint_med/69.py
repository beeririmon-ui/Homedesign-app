from go import *
exec(open(S+'67.py').read().split('\n',1)[1])
a=cv2.imread(S+'n4.png').astype(np.float32);m=cv2.imread(S+'m0.png').astype(np.float32);Y=np.arange(1530,dtype=np.float32)[:,None,None];k=np.clip((26-Y)/10,0,1);a=a*(1-k)+m*k;cv2.imwrite(S+'n4b.png',a.clip(0,255).astype(np.uint8))
back(S+'n4b.png',[600,400,1400,850],S+'MB0-wall-L-1.png',S+'n5.png',[[(618,418),(1385,418),(1385,706),(618,706)]],f=18)
G='The glow on the wall is exactly as it is in image 1: small, close round the shade, no second patch under it, none on the ledge. The round oak plate throws one soft shadow on the wall to its right, low.'
run('wall-R','n5.png',1,extra=G,sub=[('The lamp throws a small warm glow on the wall;','')])
