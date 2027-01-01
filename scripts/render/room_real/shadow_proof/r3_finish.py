"""Round 3: new files (never overwrite), the pixel check of every product mask against the pre-FB174 pictures, manifests, x2 sheets with digits only."""
from sp import *
OL=R+'assets/renders/room-real-boho-living-2027-01-01/';SL=C71+'paint-living/shadow/'
assert not any(os.path.exists(p) for p in(O+'mb1--v5.png',O+'mb0--v6.png',OL+'m0-b--v4.png'))
n1=cv2.imread(S+'r3-mb1-d.png');n0=cv2.imread(S+'r3-mb0-new.png');l1=cv2.imread(SL+'r3.png')
for p,i in((O+'mb1--v5.png',n1),(O+'mb0--v6.png',n0),(OL+'m0-b--v4.png',l1)): cv2.imwrite(p,i,[cv2.IMWRITE_PNG_COMPRESSION,9])
n1=cv2.imread(O+'mb1--v5.png');n0=cv2.imread(O+'mb0--v6.png');l1=cv2.imread(OL+'m0-b--v4.png');p1=cv2.imread(O+'mb1--v2.png');p0=cv2.imread(O+'mb0--v3.png');pl=cv2.imread(OL+'m0-b--v2.png')
def chk(new,old,m):
  d=np.abs(new.astype(int)-old).max(2);e=cv2.erode(m,np.ones((3,3),np.uint8))>0;f=m>0;return dict(mask_px=int(f.sum()),changed=int((d[f]>0).sum()),changed_over_8=int((d[f]>8).sum()),inner_px=int(e.sum()),inner_changed=int((d[e]>0).sum()))
A=dict(np.load(S+'mb1-masks-final.npz'));B=A;hm=np.load(S+'r3-mag-wires.npy');box=np.zeros(hm.shape,np.uint8);box[1020:1350,2140:2390]=255
V=dict(mb1_vs_mb1_v2={**{k:chk(n1,p1,A[k]) for k in('sill','shelfL','shelfR','tray','candles')},**{k:chk(n1,p1,B[k]) for k in('nvase','pitcher','jar')},'magazine_holder_wires_and_cane':chk(n1,p1,hm&box)})
Z=np.load(C71+'paint-med/mb0-masks.npz');V['mb0_vs_mb0_v3']={k:chk(n0,p0,(Z[k]>127).astype(np.uint8)*255) for k in Z.files if k not in('bed','throw','curtains','pillowcases','cushions')}
ML=dict(np.load(SL+'masks.npz'));V['living_vs_m0_b_v2']={k:chk(l1,pl,ML[k]) for k in ML}
V['note']='mb1: the masks the products were restored by (mb1-masks-final.npz): round-1 masks for sill vase, both shelf vases, tray and plates (white shelf vase without its two lowest rows: the old black base line), complete round-3 masks for left-table vase, pitcher and jar. mb0: the masks of the first painter (mb0-masks.npz), untouched. living: the two lamp masks. changed = any difference in any channel; inner = the mask 1 px in.'
json.dump(V,open(S+'r3-product-check.json','w'),indent=1);print(json.dumps({g:{k:(v['mask_px'],v['changed'],v['inner_changed']) for k,v in d.items()} for g,d in V.items() if g!='note'}))
def areas(a,b):
  d=(np.abs(a.astype(int)-b).max(2)>3).astype(np.uint8);n,lab,st,_=cv2.connectedComponentsWithStats(cv2.dilate(d,np.ones((41,41))));return [[int(st[i,0]),int(st[i,1]),int(st[i,0]+st[i,2]),int(st[i,1]+st[i,3])] for i in range(1,n)]
def sheet(Zs,path):
  cells=[]
  for i,(a,b,q,f) in enumerate(Zs,1):
    c=cv2.resize(np.vstack([a[q[1]:q[3],q[0]:q[2]],b[q[1]:q[3],q[0]:q[2]]]),None,fx=f,fy=f,interpolation=cv2.INTER_CUBIC);cv2.line(c,(0,c.shape[0]//2),(c.shape[1],c.shape[0]//2),(255,255,255),3)
    cv2.putText(c,str(i),(14,46),cv2.FONT_HERSHEY_SIMPLEX,1.5,(255,255,255),7);cv2.putText(c,str(i),(14,46),cv2.FONT_HERSHEY_SIMPLEX,1.5,(0,0,0),3);cells.append(c)
  W=max(c.shape[1] for c in cells);s=np.vstack([np.pad(c,((0,8),(0,W-c.shape[1]),(0,0)),constant_values=255) for c in cells]);cv2.imwrite(path,s,[1,88]);print(path,s.shape)
v1=cv2.imread(O+'mb1--v4.png');v0=cv2.imread(O+'mb0--v5.png');lv=cv2.imread(OL+'m0-b--v3.png')
sheet([(v0,n0,[1880,800,2240,1030],2),(v1,n1,[1770,770,1970,930],2),(v1,n1,[2090,1180,2470,1400],2),(v1,n1,[580,620,800,800],2),(v0,n0,[40,680,600,1010],2),(v0,n0,[1150,440,1850,720],2)],C71+'paint-med/shadow-proof-r3.jpg')
sheet([(lv,l1,[1980,440,2330,720],2)],C71+'paint-living/shadow-proof-living-r3.jpg')
sha=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest();J=json.load(open(L))['jobs'];calls=[dict(id=k,usd=v['cost_usd'],state=v['state'],prompt='assets/prompts/fb174-shadow-2027-01-01/'+k[len('FB174-r3-'):]+'.json') for k,v in J.items() if k.startswith('FB174-r3-')]
d=json.load(open(O+'manifest.json'))
f=d['frames']['mb1'];f.update(picture='mb1--v5.png',replaces='mb1--v4.png');f['changes_v5']=['FB174 round 3. N-2: pitcher, small jar and left-table vase restored from mb1--v2 by complete masks; the jar has its wide flared rim again (as in the seller photo); the narrow rim of v4 was painted by the take outside the old mask',
 'M1-7 magazine holder: the cane-net shadow on the tiles is gone; the tiles under it painted again (mag-r3-1), colour brought to the floor round it; wires and cane keep their pixels','sill vase: the handle loop of the shutter shadow closed in code, the same shading as MB0']
f['diff_v5_to_v4']=dict(changed_areas=areas(n1,v1))
f=d['frames']['mb0'];f.update(picture='mb0--v6.png',replaces='mb0--v5.png');f['changes_v6']=['FB174 round 3, built from mb0--v3 again. N-1, N-3: nothing is replaced by the plate any more; the old shadows are divided out of the frame own pixels and the MB1 shading multiplied in, outside the product masks; table top of v3 untouched','sill vase: take sill0-r2-2, loop closed in code']
f['diff_v6_to_v5']=dict(changed_areas=areas(n0,v0));d['shadow_proof']['round3']=dict(calls=calls,product_check=V,sheet='$HD_SCRATCH/collage71/paint-med/shadow-proof-r3.jpg',status='not judged by QA; the maker does not declare it passed')
d['light']['products']['magazine-holder']='open shade (the floor patch starts at y 1400 in MB1)';d['sha256']['mb1--v5']=sha(O+'mb1--v5.png');d['sha256']['mb0--v6']=sha(O+'mb0--v6.png');d['version']+=1;d['status']='FB174 round 3 (mb1--v5, mb0--v6), waits for QA and the owner; '+d['status'].split('; ',1)[-1];json.dump(d,open(O+'manifest.json','w'),ensure_ascii=False,indent=1)
m=json.load(open(OL+'manifest.json'));m['earlier_pictures']+=['m0-b--v3.png'];m['sha256_earlier']['m0-b--v3']=sha(OL+'m0-b--v3.png');m.update(picture='m0-b--v4.png',sha256=sha(OL+'m0-b--v4.png'))
m['v4']=dict(what='audit N-4: the faint peach patch right of the right wall lamp evened to the plaster above and below it, in code (scripts/render/room_real/shadow_proof/r3_living.py); lamps untouched',changed_areas=areas(l1,lv),product_check=V['living_vs_m0_b_v2'],sheet='$HD_SCRATCH/collage71/paint-living/shadow-proof-living-r3.jpg')
m['status']='S1: v4 (FB174 round 3), waits for QA; not approved';json.dump(m,open(OL+'manifest.json','w'),ensure_ascii=False,indent=1);print(round(sum(c['usd'] for c in calls),4))
cv2.imwrite(S+'v-r3.jpg',np.vstack([cv2.resize(x,(1360,765),interpolation=cv2.INTER_AREA) for x in(n1,n0)]),[1,85])
