"""N-3, mb0--v6 -> mb0--v7, code only: the brown shelf vase. The light line along its lower right edge sits on the last 1-2 px of the first painter's mask and the 1-2 px outside it (the old halo of the v3 edge); each row's run of light pixels takes the vase surface mirrored about the mask edge (2 px and more inside) (the contour is followed row by row), with a 1 px soft outer edge. The cut right base corner is
completed as a round foot: the pixels under the diagonal, inside a quarter round, take the vase surface 4 px up and 3 px left."""
from sp import *
assert not os.path.exists(O+'mb0--v7.png');a=cv2.imread(O+'mb0--v6.png');Z=np.load(C71+'paint-med/mb0-masks.npz');m=Z['shelf_vase_left']>127;g=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY).astype(int);o=a.copy();ch=np.zeros(m.shape,bool)
for y in range(572,671):
  xe=np.nonzero(m[y])[0].max();wall=int(np.median(g[y,xe+9:xe+16]));inner=int(np.median(g[y,xe-10:xe-4]));br=[x for x in range(xe-3,xe+7) if g[y,x]>max(wall,inner)+(8 if y<626 else 14)]
  if not br: continue
  x0=min(br)-1
  for x in range(x0,max(br)+2): o[y,x]=a[y,x0-2-(x-x0)];ch[y,x]=True        # the light run and 1 px each side take the surface mirrored about its inner end (2 px and more inside)
foot={664:1307,665:1307,666:1307,667:1307,668:1306,669:1306,670:1305,671:1304,672:1302,673:1299,674:1295}
for y,xf in foot.items():
  xs=np.nonzero(m[y])[0];xe=xs.max() if len(xs) and xs.max()>1280 else 1290
  for x in range(xe+1,xf+1): o[y,x]=a[y-4,x-3] if m[y-4,x-3] else a[y-6,x-5];ch[y,x]=True
go=cv2.cvtColor(o,cv2.COLOR_BGR2GRAY)
for y in range(660,671):
  for x in range(1298,1312):
    if go[y,x]>92: o[y,x]=a[y-6,x-5];ch[y,x]=True          # what is left of the light line at the foot
sm=cv2.GaussianBlur(o,(0,0),.8);o[ch]=sm[ch]               # the new edge is evened along the contour
soft=cv2.GaussianBlur(o,(0,0),.6);edge=cv2.dilate(ch.astype(np.uint8),np.ones((3,3),np.uint8))>0;edge&=~ch&~m;o[edge]=soft[edge]
cv2.imwrite(O+'mb0--v7.png',o,[cv2.IMWRITE_PNG_COMPRESSION,9]);d=np.abs(o.astype(int)-a).max(2)>0
print('replaced edge/foot pixels',int(ch.sum()),'softened beside them',int(edge.sum()),'changed inside the old mask',int((d&m).sum()),'changed in the whole frame',int(d.sum()))
q=[1262,590,1342,690];cv2.imwrite(C71+'paint-med/shadow-proof-r4.jpg',cv2.resize(np.hstack([a[q[1]:q[3],q[0]:q[2]],o[q[1]:q[3],q[0]:q[2]]]),None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC),[1,92])
cv2.imwrite(S+'x8.jpg',cv2.resize(np.hstack([a[q[1]:q[3],q[0]:q[2]],o[q[1]:q[3],q[0]:q[2]]]),None,fx=6,fy=6,interpolation=cv2.INTER_CUBIC),[1,92])
d0=d;d=json.load(open(O+'manifest.json'));f=d['frames']['mb0'];f.update(picture='mb0--v7.png',replaces='mb0--v6.png');f['changes_v7']=[f'N-3, code only, the one allowed product-pixel change: light rim along the lower right edge of the brown shelf vase replaced by the vase surface 3 px in, right base corner completed as a round foot; {int(ch.sum())} pixels replaced, {int(edge.sum())} softened beside them; {int((d0&m).sum())} of the changed pixels are inside the first painter mask of the vase (scripts/render/room_real/shadow_proof/r4_vase.py)']
d['sha256']['mb0--v7']=hashlib.sha256(open(O+'mb0--v7.png','rb').read()).hexdigest();d['version']+=1;json.dump(d,open(O+'manifest.json','w'),ensure_ascii=False,indent=1)
