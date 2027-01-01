"""Step 5: new files (never overwrite), the light sheet and the manifest, the x2 before/after proof sheet."""
from sp import *
assert not os.path.exists(O+'mb1--v3.png') and not os.path.exists(O+'mb0--v4.png')
n1=cv2.imread(S+'mb1-new.png');n0=cv2.imread(S+'mb0-new.png');v1=cv2.imread(O+'mb1--v2.png');v0=cv2.imread(O+'mb0--v3.png')
cv2.imwrite(O+'mb1--v3.png',n1,[cv2.IMWRITE_PNG_COMPRESSION,9]);cv2.imwrite(O+'mb0--v4.png',n0,[cv2.IMWRITE_PNG_COMPRESSION,9])
def areas(a,b):
  d=(np.abs(a.astype(int)-b).max(2)>3).astype(np.uint8);n,lab,st,_=cv2.connectedComponentsWithStats(cv2.dilate(d,np.ones((41,41))));return [[int(st[i,0]),int(st[i,1]),int(st[i,0]+st[i,2]),int(st[i,1]+st[i,3])] for i in range(1,n)]
M1=dict(np.load(S+'mb1-masks.npz'));M0=np.load(C71+'paint-med/mb0-masks.npz');p1=np.zeros(n1.shape[:2],bool);p0=np.zeros(n1.shape[:2],bool)
for k in M1: p1|=cv2.erode(M1[k],np.ones((3,3),np.uint8))>127
for k in M0.files:
  if k not in('bed','throw','curtains','pillowcases','cushions'): p0|=M0[k]>127
keep=dict(mb1=int((np.abs(n1.astype(int)-v1).max(2)[p1]>0).sum()),mb0=int((np.abs(n0.astype(int)-v0).max(2)[p0]>0).sum()))
# proof sheet: before on top, after below, x2, digits only
Z=[(v1,n1,[1190,420,1790,680]),(v1,n1,[1690,700,2100,970]),(v1,n1,[560,620,1110,880]),(v0,n0,[1150,440,1850,720]),(v0,n0,[1880,800,2240,1010]),(v0,n0,[40,680,800,1010])]
cells=[]
for i,(a,b,q) in enumerate(Z,1):
  c=cv2.resize(np.vstack([a[q[1]:q[3],q[0]:q[2]],b[q[1]:q[3],q[0]:q[2]]]),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC);cv2.line(c,(0,c.shape[0]//2),(c.shape[1],c.shape[0]//2),(255,255,255),3)
  cv2.putText(c,str(i),(14,46),cv2.FONT_HERSHEY_SIMPLEX,1.5,(255,255,255),7);cv2.putText(c,str(i),(14,46),cv2.FONT_HERSHEY_SIMPLEX,1.5,(0,0,0),3);cells.append(c)
W=max(c.shape[1] for c in cells);sheet=np.vstack([np.pad(c,((0,8),(0,W-c.shape[1]),(0,0)),constant_values=255) for c in cells]);cv2.imwrite(C71+'paint-med/shadow-proof.jpg',sheet,[1,88]);print('sheet',sheet.shape)
sha=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest()
d=json.load(open(O+'manifest.json'));J=json.load(open(L))['jobs'];calls=[dict(id=k,usd=v['cost_usd'],state=v['state'],prompt=f"assets/prompts/fb174-shadow-2027-01-01/{k[len(PRE):]}.json") for k,v in J.items() if k.startswith(PRE)]
d['light']=dict(rule='FB174: one light sheet per room, before any call',source='one window, left wall (W-master of docs/house-plan.json: plane X -2.30, Y 18.10-19.60, sill 0.75, head 2.70); late-afternoon sun; the three lamps are on but weak',
 sun_vector=dict(world_xyz=SUN.round(3).tolist(),axes='docs/house-plan.json: metres, X right, Y west, Z up; the vector is the direction the light travels',elevation_deg=34,
  estimate='from the painted empty-room plate MB1, not from a sun calculation: (1) the wall streak, the ledge spot and the headboard patch step down to the right at about 0.7 m per metre along the bed wall (X -2.1 to -0.8, Z 1.7 to 0.8); (2) the branch shadows on the shutter fall to the lower right; (3) the floor patch at X 1.0-1.7 is reached from the window head (2.70 m) at that slope; (4) Y: the patches on the bed wall begin about 1 m from the corner',
  uncertainty='about +-10 degrees. The plate is a painting: the olive tree at the right throws its shadow as if lit from behind the camera at about 13 degrees; that shadow is not part of this sheet and was not touched'),
 sun_patches_mb1_px=dict(note='outlines read on the empty-room plate collage71/empty/MB1.png, about +-30 px; x0 y0 x1 y1',wall=[950,400,1150,560],ledge=[1120,605,1200,632],headboard=[1220,690,1340,745],bed=[[980,1090,1250,1350],[940,1290,1050,1440]],sill=[560,749,757,776],shutter=[530,195,645,705],floor=[[1900,1400,2720,1530],[1100,1480,1500,1530]]),
 sun_patches_world_m=dict(wall_y_17_66=dict(x=[-2.12,-1.40],z=[1.25,1.71]),ledge=dict(x=[-1.50,-1.24],z=1.10),headboard=dict(x=[-1.18,-0.82],z=[0.80,0.93]),floor_z_0=dict(x=[1.0,1.7],y=[18.45,18.9])),
 products={'sill-vase':'sun (on the sill, in the beam that comes through the glass)','shelf-vase-left':'open shade (ledge X -0.86, right of the last sun patch; the wall behind it is not lit on the plate)','shelf-vase-right':'open shade (ledge X -0.07)',
  'nightstand-vase':'open shade (left table, behind the curtain stack; only the front left corner of the table top catches filtered sun)','nightstand-tray':'open shade','trinket-dish':'open shade',
  'bedside-carafe':'open shade (right table X 0.41: the bed, pillows and headboard stand between it and the window; no patch on the table or the wall on the plate)','candle-holders':'open shade','others':'not assessed in this proof'},
 measured=dict(ledge_lip='Y 17.84, Z 1.103 (vase bases of both views triangulate within 5 mm)',table_top_z=0.55,sill_z=0.743))
f=d['frames']['mb1'];f.update(picture='mb1--v3.png',replaces='mb1--v2.png');f['changes_v3']=['FB174 shadow proof: the old shadows and base lines of the six objects removed in code (empty-room plate, tone matched); surroundings painted again without any shadow order (shelf-1, rightw-alt, left-1); products keep the pixels of mb1--v2 inside their masks (1 px contour from the take)','sheet x2-sheet-mb1.jpg still shows v2: not remade here'];f['diff_v3_to_v2']=dict(changed_areas=areas(n1,v1),product_pixels_changed=keep['mb1'])
f=d['frames']['mb0'];f.update(picture='mb0--v4.png',replaces='mb0--v3.png');f['changes_v4']=['FB174 shadow proof: wall shadows of the shelf vases and of the pitcher and jar removed with the empty-room plate; the new shadows of MB1 carried over plane by plane (wall Y 17.66, ledge lip Y 17.84, right table top Z 0.546) by geo2.plane_H; sill vase: one call (sill0-1), because the sill is a sliver in MB1 and the shutter is another plane; products keep the pixels of mb0--v3','sheet x2-sheet-mb0--v3.jpg still shows v3'];f['diff_v4_to_v3']=dict(changed_areas=areas(n0,v0),product_pixels_changed=keep['mb0'])
d['shadow_proof']=dict(rule='FB174',doc='docs/qa/shadow-proof-2027-01-01.md',sheet='$HD_SCRATCH/collage71/paint-med/shadow-proof.jpg',code='scripts/render/room_real/shadow_proof/',calls=calls,usd=round(sum(c['usd'] for c in calls),4),cap_usd=CAP,status='not judged by QA; the maker does not declare it passed')
d['sha256']['mb1--v3']=sha(O+'mb1--v3.png');d['sha256']['mb0--v4']=sha(O+'mb0--v4.png');d['version']=d.get('version',5)+1;d['status']='FB174 shadow proof on both frames (mb1--v3, mb0--v4), waits for QA and the owner; '+d['status']
json.dump(d,open(O+'manifest.json','w'),ensure_ascii=False,indent=1);print(keep,d['shadow_proof']['usd'],[c['id'] for c in calls])
