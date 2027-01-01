"""Round 2: new files (never overwrite), manifests (light sheet of the boho living), two x2 before/after sheets with digits only."""
from sp import *
OL=R+'assets/renders/room-real-boho-living-2027-01-01/';SL=C71+'paint-living/shadow/'
assert not any(os.path.exists(p) for p in(O+'mb1--v4.png',O+'mb0--v5.png',OL+'m0-b--v3.png'))
n1=cv2.imread(S+'r2-mb1-new.png');n0=cv2.imread(S+'r2-mb0-new.png');v1=cv2.imread(O+'mb1--v3.png');v0=cv2.imread(O+'mb0--v4.png');l1=cv2.imread(SL+'clean.png');l0=cv2.imread(OL+'m0-b--v2.png')
for p,i in((O+'mb1--v4.png',n1),(O+'mb0--v5.png',n0),(OL+'m0-b--v3.png',l1)): cv2.imwrite(p,i,[cv2.IMWRITE_PNG_COMPRESSION,9])
def areas(a,b):
  d=(np.abs(a.astype(int)-b).max(2)>3).astype(np.uint8);n,lab,st,_=cv2.connectedComponentsWithStats(cv2.dilate(d,np.ones((41,41))));return [[int(st[i,0]),int(st[i,1]),int(st[i,0]+st[i,2]),int(st[i,1]+st[i,3])] for i in range(1,n)]
M1=dict(np.load(S+'mb1-masks.npz'));M0=dict(np.load(S+'mb0-masks-r2.npz'));ML=dict(np.load(SL+'masks.npz'))
def kept(M,new,old,er=True):
  p=np.zeros(new.shape[:2],bool)
  for k in M: p|=(cv2.erode(M[k],np.ones((3,3),np.uint8)) if er else M[k])>127
  return int((np.abs(new.astype(int)-old).max(2)[p]>0).sum())
keep=dict(mb1_vs_v2=kept(M1,n1,cv2.imread(O+'mb1--v2.png')),mb0_vs_v3=kept(M0,n0,cv2.imread(O+'mb0--v3.png'),False),living_vs_v2=kept(ML,l1,l0,False))
def sheet(Z,path):
  cells=[]
  for i,(a,b,q,f) in enumerate(Z,1):
    c=cv2.resize(np.vstack([a[q[1]:q[3],q[0]:q[2]],b[q[1]:q[3],q[0]:q[2]]]),None,fx=f,fy=f,interpolation=cv2.INTER_CUBIC);cv2.line(c,(0,c.shape[0]//2),(c.shape[1],c.shape[0]//2),(255,255,255),3)
    cv2.putText(c,str(i),(14,46),cv2.FONT_HERSHEY_SIMPLEX,1.5,(255,255,255),7);cv2.putText(c,str(i),(14,46),cv2.FONT_HERSHEY_SIMPLEX,1.5,(0,0,0),3);cells.append(c)
  W=max(c.shape[1] for c in cells);s=np.vstack([np.pad(c,((0,8),(0,W-c.shape[1]),(0,0)),constant_values=255) for c in cells]);cv2.imwrite(path,s,[1,88]);print(path,s.shape)
sheet([(v1,n1,[1190,420,1790,680],2),(v1,n1,[1690,700,2100,970],2),(v1,n1,[560,620,1110,880],2),(v0,n0,[1150,440,1850,720],2),(v0,n0,[1880,800,2240,1010],2),(v0,n0,[40,680,800,1010],2)],C71+'paint-med/shadow-proof-r2.jpg')
sheet([(l0,l1,[1150,470,1450,720],2),(l0,l1,[1950,430,2300,700],2),(l0,l1,[1050,380,2350,800],1)],C71+'paint-living/shadow-proof-living.jpg')
sha=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest();J=json.load(open(L))['jobs'];calls=[dict(id=k,usd=v['cost_usd'],state=v['state'],prompt='assets/prompts/fb174-shadow-2027-01-01/'+k[len('FB174-r2-'):]+'.json') for k,v in J.items() if k.startswith('FB174-r2-')];usd=round(sum(c['usd'] for c in calls),4)
d=json.load(open(O+'manifest.json'))
f=d['frames']['mb1'];f.update(picture='mb1--v4.png',replaces='mb1--v3.png');f['changes_v4']=['FB174 round 2. White amphora on the ledge: surroundings painted again (shelf-r2-1), the grey arc under the base is gone and its wall shading now matches the left vase',
 'pitcher and jar: soft contact on the table top from rightw-r2-1, table top only; the wall of v3 stays; 12 px of old wall that sat inside the pitcher mask removed from the mask',
 'sill vase: the shutter shading is the MB0 take sill0-r2-2, scaled 0.556 about the vase base (size ratio of the vase in the two views); the 15 px sill strip keeps v3']
f['diff_v4_to_v3']=dict(changed_areas=areas(n1,v1),product_pixels_changed_vs_v2=keep['mb1_vs_v2'])
f=d['frames']['mb0'];f.update(picture='mb0--v5.png',replaces='mb0--v4.png');f['changes_v5']=['FB174 round 2. Carried again from the round-2 MB1 by the planes (wall, ledge lip, table top)','masks: dark base rows cut (both shelf vases, pitcher and jar, plates); left shelf vase 2 px in at its right edge (the light rim was inside the mask)',
 'right table top: old contact shadows inpainted, then the new contact carried by the table plane Z 0.546; right wall fill takes the colour of the frame beside it (pink cast gone); carried shading limited to +-3% colour',
 'sill vase: take sill0-r2-2 (softer with distance; second of two takes)'];f['diff_v5_to_v4']=dict(changed_areas=areas(n0,v0),product_pixels_changed_vs_v3=keep['mb0_vs_v3'])
d['shadow_proof']['round2']=dict(calls=[c for c in calls if 'sconces' not in c['id']],sheet='$HD_SCRATCH/collage71/paint-med/shadow-proof-r2.jpg',status='not judged by QA; the maker does not declare it passed')
d['light']['products']['sill-vase']+='; its shadow falls on the sill and on the shutter leaf to its right (round 2: painted once, in MB0, and carried to MB1 relative to the vase)'
d['sha256']['mb1--v4']=sha(O+'mb1--v4.png');d['sha256']['mb0--v5']=sha(O+'mb0--v5.png');d['version']+=1;d['status']='FB174 round 2 (mb1--v4, mb0--v5), waits for QA and the owner; '+d['status'];json.dump(d,open(O+'manifest.json','w'),ensure_ascii=False,indent=1)
m=json.load(open(OL+'manifest.json'))
m['light']=dict(rule='FB174',source='the balcony door in the left wall (W-living: plane X -2.30, Y 0.90-2.70); late-afternoon sun; pendant off, both wall lamps on',
 sun_vector=dict(world_xyz=[0.6,-0.62,-0.5],axes='docs/house-plan.json; direction the light travels',elevation_deg=30,estimate='from the empty-room plate: the upper edge of the dappled patch on the sofa wall (Y 0) falls 0.6 m over 0.6 m (X -1.35, Z 1.64 to X -0.76, Z 1.04); the audit read about 35 degrees on the stripes; the patch begins about 0.85 m from the corner',uncertainty='about +-15 degrees; the shadow of the corner plant in the plate runs to the right with almost no fall, which does not fit: it is the room base and was not touched'),
 sun_patches_px=dict(note='sofa wall, read on collage71/empty/M0-B.png; polygon x,y',dappled_patch=[[1050,650],[1100,623],[1160,640],[1310,836],[1310,880],[1050,880]],lower_wall_under_frames='x 1330-1760, y from about 740 down to the sofa; the white paper of the three frames is not sun'),
 products={'accent-sconces left':'open shade: box 1221,548,1310,661 lies above the patch (the patch top under it is at y 690-836); sun pixels in the box and where a shadow would land: 0','accent-sconces right':'open shade: no sun patch on that part of the wall','wall-decor':'open shade','others':'not assessed in this proof'})
m.update(picture='m0-b--v3.png',sha256=sha(OL+'m0-b--v3.png'));m['earlier_pictures']=m.get('earlier_pictures',[])+['m0-b--v2.png'];m['sha256_earlier']={'m0-b--v2':sha(OL+'m0-b--v2.png')}
m['v3']=dict(rule='FB174, audit L-1 and L-2 of docs/qa/shadow-audit-2027-01-01.md',what='both wall lamps hang in open shade by the light sheet, so neither casts a silhouette: the two old silhouettes (shade, rod, cord) were removed in code with the empty-room plate, tone matched; the lamps and their own warm glow keep the pixels of v2',
 not_used='take FB174-r2-sconces-r2-1 (no silhouette, but an orange glow with a weave pattern 150 px wide, too strong for daylight): $HD_SCRATCH/collage71/paint-living/shadow/take.png',
 code='scripts/render/room_real/shadow_proof/living_clean.py, living_back.py',calls=[c for c in calls if 'sconces' in c['id']],changed_areas=areas(l1,l0),lamp_pixels_changed=keep['living_vs_v2'],sheet='$HD_SCRATCH/collage71/paint-living/shadow-proof-living.jpg',doc='docs/qa/shadow-proof-2027-01-01.md')
m['status']='S1: v3 (FB174: lamp silhouettes removed), waits for QA; not approved';json.dump(m,open(OL+'manifest.json','w'),ensure_ascii=False,indent=1);print(keep,usd,[c['id'] for c in calls])
cv2.imwrite(S+'v-r2.jpg',np.vstack([cv2.resize(x,(1360,765),interpolation=cv2.INTER_AREA) for x in(n1,n0,l1)]),[1,85])
