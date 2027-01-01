from go import *
O=R+'assets/renders/room-real-med-master-2027-01-01/';assert not os.path.exists(O+'mb0--v2.png')
im=cv2.imread(S+'p7.png');cv2.imwrite(O+'mb0--v2.png',im,[cv2.IMWRITE_PNG_COMPRESSION,9])
bx={'window':[0,160,800,610],'window jar, left table':[0,640,800,1090],'left tassels':[340,960,1140,1410],'right tassels':[1740,960,2540,1410],'pillows, cushion':[880,660,1680,1110],'lamps, ledge, tree':[1920,400,2720,850],'linen, foot end':[900,1080,1700,1530],'corner':[1920,1080,2720,1530]};T=[]
for k,b in bx.items():
  c=cv2.resize(im[b[1]:b[3],b[0]:b[2]],None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC);cv2.putText(c,k+' x2',(20,45),0,1.2,(0,0,0),6);cv2.putText(c,k+' x2',(20,45),0,1.2,(255,255,255),2);T.append(c)
cv2.imwrite(O+'x2-sheet-mb0--v2.jpg',np.vstack([np.hstack(T[i:i+2]) for i in range(0,8,2)]),[1,86])
d=json.load(open(O+'manifest.json'));J={k:v for k,v in json.load(open(L))['jobs'].items() if k.startswith('FB173-med-')};J0={k:v for k,v in J.items() if 'MB0' in k};f=d['frames']['mb0'];f.update(picture='mb0--v2.png',sheet='x2-sheet-mb0--v2.jpg',replaces='mb0.png',qa='docs/qa/med-master-mb0-qa-2027-01-01.md')
N={'sill-vase':([135,733,278,914],'21.3x27.0'),'shelf-vase-left':([1224,518,1323,676],'18.0x28.7'),'shelf-vase-right':([1674,535,1745,677],'12.9x25.8 with handles'),'nightstand-tray':([597,966,772,994],'30.6'),'nightstand-vase':([619,821,697,977],'13.8x27.6 with handles'),'trinket-dish':([690,972,753,987],'11.0'),'bedside-carafe':([1946,850,2110,984],'pitcher 14.5x24.0, jar 12.8x15.1'),'candle-holders':([1979,985,2130,1001],'10.7 and 10.7'),'pillowcases':([954,768,1768,956],'about 69 and 67 wide'),'cushions':([1182,848,1484,988],'about 49 wide'),'throw':([405,1029,2295,1242],'about 178 long with the tassels, about 95 deep (perspective estimate)'),'magazine-holder':([2472,1071,2691,1371],'34.4x47.1 over all, 29 between the front feet')}
sc=iter([([662,447,792,612],'shade 15.8'),([1929,447,2059,613],'shade 15.8')])
for p in f['products']:
  if p['slot'] in N: p['box'],p['measured_cm']=N[p['slot']]
  elif p['slot']=='bedside-sconces': p['box'],p['measured_cm']=next(sc)
  if p['slot']=='throw': p['painted_by']='FB173-med-MB0-bed-edge-1, bed-edge-2';p['note']='separate twisted tassels at both ends'
  if p['slot']=='curtains': p['box'],p['measured_cm']=[366,38,560,1255],'not measured'
f['box_note']='Measured on mb0--v2.png: segmentation (colour or grabCut) for the hard products, pillows and cushion, each box checked by eye on an enlarged overlay and corrected where the segmentation cut a handle, a corner, the tray or a plate; tassels, holder and curtain read by eye. About 2-4 px. Centimetres = box / camera scale at the planned place; soft things are estimates.'
f['changes_v2']=['P1 window: shutter of MB1 (one tall panel, sun, branch shadows) carried to this view in the input, frame cream, painted again (shutter-1); wood tone brought to MB1 in code','P2 bed: edges on the lines of the camera (x 186 and 2534 at y 1395, a few cm of soft overhang), no cloth on the floor. The wooden base is NOT visible: the hem of MB1 (about 25 cm high) falls at y about 1747, below the picture, as the QA also says','P3 separate twisted tassels','P4 calm linen; folds and sun patch of the foot end carried from MB1 by the planes of the bed (bed-edge-1, bed-edge-2)','P5 wall and ledge run on behind the olive leaves','P6 upper right corner: one plaster texture','P7 light of the floor lamp on wall and ledge carried from MB1 by the wall plane; halo along the pole and cut glow removed','P8 table corner, strokes beside the tray, blot between the vases, bluish dots','P9 cane in the tone of MB1']
d['version']=4;d['status']='fixes P1-P9 done, waits for the independent re-check of P1-P9 and of the pair'
d['calls'].update(count=len(J),usd=round(sum(v['cost_usd'] for v in J.values()),4));d['calls']['mb0'].update(count=len(J0),usd=round(sum(v['cost_usd'] for v in J0.values()),4));have={c['id'] for c in d['calls']['list']}
for k,v in J.items():
  if k not in have: d['calls']['list'].append(dict(id=k,usd=v['cost_usd'],note=v['note'],prompt='assets/prompts/fb173-2027-01-01/med-'+k[10:]+'.json'))
d['sha256']['mb0--v2']=hashlib.sha256(open(O+'mb0--v2.png','rb').read()).hexdigest();json.dump(d,open(O+'manifest.json','w'),indent=1,ensure_ascii=False);print(d['calls']['count'],d['calls']['usd'],d['calls']['mb0'])
m=cv2.imread(O+'mb1--v2.png');cv2.imwrite(S+'mb1-v2-and-mb0-v2.jpg',np.hstack([m,np.full((1530,24,3),255,np.uint8),im]),[1,91])
