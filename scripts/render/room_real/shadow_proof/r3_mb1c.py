"""Round 3, MB1 last step (after r3_mag.py back): every product gets the pixels of mb1--v2 by its whole mask, not 1 px in (sill vase, brown shelf vase, tray, plates);
the white shelf vase by its whole mask except its two lowest rows (they hold the old black base line). Left of the sill vase the takes of round 1 had left a grey-blue streak
beside the handle (outside the mask): left of the vase axis and above the sill the window is that of mb1--v2 again. Writes r3-mb1-d.png."""
from sp import *
n=cv2.imread(S+'r3-mb1-c.png');p=cv2.imread(O+'mb1--v2.png');A=dict(np.load(S+'mb1-masks.npz'));o=n.astype(np.float32)
ys,xs=np.nonzero(A['sill']);ax=int(xs[ys>=ys.max()-4].mean());w=np.zeros(n.shape[:2],np.float32);w[600:752,540:ax]=1;w=cv2.GaussianBlur(w,(0,0),2);w[:,ax+3:]=0;w[752:]=0;o=o*(1-w[...,None])+p*w[...,None];o=o.clip(0,255).astype(np.uint8)
for k in('sill','shelfL','tray','candles'): o[A[k]>0]=p[A[k]>0]
m=A['shelfR'].copy();yy=np.nonzero(m)[0].max();m[yy-1:]=0;o[m>0]=p[m>0];A['shelfR']=m;np.savez_compressed(S+'mb1-masks-final.npz',**{**A,**{k:v for k,v in np.load(S+'mb1-masks-r3.npz').items() if k in('nvase','pitcher','jar')}});cv2.imwrite(S+'r3-mb1-d.png',o)
