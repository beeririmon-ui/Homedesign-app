import json, os, cv2, numpy as np
R='/home/user/homedesign-app'
er=json.load(open(f'{R}/site/tools/tour/empty-rooms.json'))
cams=er['cameras']
GROUP_HE={'entry':'כניסה','dining':'מטבח','bath':'חדר רחצה','master':'חדר שינה','boy':'חדר הילד','girl':'חדר הילדה','work':'חדר עבודה'}
F=[
 # key, style, manifest path, group, frame_he, camera, room_plan, slots_file
 ('master','nordic','assets/renders/master/nordic/fb128-2026-12-19/manifest-wheels-fb128-MB0.json','master','קיר המיטה','MB0','master','master'),
 ('master-mb1','nordic','assets/renders/master/nordic/fb128-2026-12-19/manifest-wheels-fb128-MB1.json','master','מרגלי המיטה','MB1','master','master'),
 ('entry-h0','nordic','assets/renders/master/nordic/fb128-2026-12-19/manifest-wheels-fb128-H0.json','entry','חלל הכניסה','H0','hall','hall'),
 ('entry-c0','nordic','assets/renders/corridor/nordic/fb130-2026-12-20/manifest-wheels-fb130-C0.json','entry','המסדרון','C0','corridor','corridor'),
 ('bath','nordic','assets/renders/bath/nordic/fb130-2026-12-20/manifest-wheels-fb130-B2.json','bath','הכיור','B2','bath','bath'),
 ('bath-b1','nordic','assets/renders/bath/nordic/fb130-2026-12-20/manifest-wheels-fb130-B1.json','bath','המקלחת','B1','bath','bath'),
 ('boy','nordic','assets/renders/boy/nordic/fb130-2026-12-20/manifest-wheels-fb130-K-boy.json','boy',None,'K-boy','boy','kids'),
 ('girl','nordic','assets/renders/girl/nordic/fb130-2026-12-20/manifest-wheels-fb130-K-girl.json','girl',None,'K-girl','girl','kids'),
 ('work','nordic','assets/renders/work/nordic/fb130-2026-12-20/manifest-wheels-fb130-W0.json','work',None,'W0','work','work'),
 ('master','modern-country','assets/renders/master/modern-country/fb130-2026-12-20/manifest-wheels-fb130-MB0.json','master','קיר המיטה','MB0','master','master'),
 ('master-mb1','modern-country','assets/renders/master/modern-country/fb130-2026-12-20/manifest-wheels-fb130-MB1.json','master','מרגלי המיטה','MB1','master','master'),
]
KIND={'floor':{'bath-mat','toilet-paper-stand','toilet-brush','storage-basket','storage-boxes','toy-basket','floor-lamp','magazine-holder','rug'},
      'wall':{'shower-curtain','curtains','roman-blind','towel-ring','bedside-sconces','wall-sconce','wall-hooks','bookshelf','bath-towels'},
      'hang':{'ceiling-lights'}}
NAME={'bath-mat':'שטיחון אמבטיה','bath-towels':'מגבות','reed-diffuser':'מפיץ ריח','shower-curtain':'וילון מקלחת','soap-dispenser':'מתקן סבון',
 'storage-basket':'סל אחסון','toilet-brush':'מברשת אסלה','toilet-paper-stand':'מעמד נייר טואלט','towel-ring':'טבעת מגבת',
 'bedding':'מצעים','bookshelf':'מדפי ספרים','cushions':'כריות נוי','desk-organizer':'כלי עפרונות','pillowcase':'ציפיות','pillowcases':'ציפיות',
 'roman-blind':'וילון רומאי','toy-basket':'סל צעצועים','ceiling-lights':'מנורות תקרה','bench-cushion':'כרית ספסל','bench-throw':'שמיכה על הספסל',
 'storage-boxes':'סל אחסון עם מכסה','wall-hooks':'מתלה יתדות','bedside-sconces':'מנורות קיר ליד המיטה','candle-holders':'פמוטים','curtains':'וילונות',
 'floor-lamp':'מנורת רגל','magazine-holder':'סל עיתונים','nightstand-tray':'מגש','nightstand-vase':'אגרטל על השידה','rug':'שטיח',
 'shelf-vase-right':'כד ופך על המדף','sill-vase':'אגרטל על אדן החלון','throw':'שמיכה מקופלת','trinket-dish':'צלוחית','bookends':'תומכי ספרים',
 'desk-lamp':'מנורת שולחן','shelf-vase':'אגרטל על המדף','wall-sconce':'מנורת קיר עם זרוע'}
PAIRS={'bedside-sconces','ceiling-lights'}
KIDS_SALE={
 'roman-blind':{'sale':'blocked','sale_he':'לא במכירה','sale_why_he':'הווילון מוצג בחדר בלבד: עוד אין אישור בכתב שהמנגנון שלו בלי חבל (תקן EN 13120).'},
 'toys':{'sale':'notify','sale_he':'ממתין לתקן EN 71','sale_why_he':'צעצוע נמכר רק אחרי דוח בדיקה לתקן הבטיחות לצעצועים (EN 71).'},
}
for key,style,mp,group,fhe,camid,rp,sf in F:
  m=json.load(open(f'{R}/{mp}'))
  folder=os.path.dirname(mp)
  cam=cams[camid]
  W,H=m['canvas']
  slots={}
  for l in sorted(m['layers'],key=lambda r:r['z']):
    if l.get('superseded'): continue
    sid=l['slot']; prod=l['product']
    a=cv2.imread(f'{R}/{folder}/{l["layer"]}',-1)[...,3]
    ys,xs=np.nonzero(a)
    x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max()
    kind=next((k for k,v in KIND.items() if sid in v),'surface')
    dv=(y1/H)-cam['v0']
    zc=cam['loc'][2]-(0.55 if kind=='surface' else 0)
    if kind in('floor','surface') and dv>0.03: d=zc*1.1852/dv
    else: d=3.0+(0.2 if kind=='wall' else 0)
    d=round(max(0.8,min(6.5,d)),2)
    card=None if prod.startswith('rug-placeholder') else prod
    e={'card':card,'kind':kind,'name_he':NAME.get(sid) or ('מכוניות עץ' if 'car' in prod else 'ארנבת רכה'),'depth_m':d}
    if card is None: e.update({'sale':'soon','sale_he':'בקרוב','sale_why_he':'ממבחר החנויות השותפות'})
    if group in('boy','girl') and sid in KIDS_SALE: e.update(KIDS_SALE[sid])
    if sid in PAIRS:
      n,lab,stt,cen=cv2.connectedComponentsWithStats((a>128).astype(np.uint8))
      big=sorted(range(1,n),key=lambda i:-stt[i,4])[:2]
      if len(big)==2 and stt[big[1],4]>0.2*stt[big[0],4]:
        anc=[[round((cen[i][0]-x0)/(x1-x0),3),round((cen[i][1]-y0)/(y1-y0),3)] for i in sorted(big,key=lambda i:cen[i][0])]
        e['anchors']=anc
    slots[sid]=e
  wheels=[w for w in m['wheels']]
  cfg={
   'note':f"FB-R1 (2026-12-20, the owner: \"נטמיע את כל המוצרים שכבר נעשו בחדרים הריקים שיש בסיור\"): the {style} {camid} frame with its QA-passed products, from render-agent's wheel manifest ({os.path.basename(mp)}; {m.get('status')}), behind HD_PUBLIC=0. The frame has no layer manifest yet (MOCK42): `wheels_stack` reads the manifest's `layers` as the default stack (z order) on its approved plate (LANCZOS to the canvas), its wheels and its light rows; superseded rows are left out; the gate is the manifest's own compose (tools/tour/gate_wheels.py, its repocheck). `shared`: its pages go onto the share build's shared sheets and its base is its plate's place on the empty rooms' sheet (tools/make-shared-pages.ts): no file of its own (the Artifact's 511 files). Kinds, names and depths are the site's (depth: from the product's foot in the frame and the camera's height; the order of the reveal only). Generated once by frontend-dev; edit freely.",
   'room':key,'group':group,'frame_he':fhe,'style':style,'name_he':GROUP_HE[group],
   'layers':folder,'manifest':os.path.basename(mp),'wheels_stack':True,'shared':True,
   'canvas':m['canvas'],
   'gate':{'kind':'wheels','max':3},
   'plan':'docs/house-plan.json','camera_from_manifest':True,
   'camera_def':{'loc':cam['loc'],'lens':24,'u0':cam['u0'],'v0':cam['v0'],'yaw':cam['yaw_deg_left']},
   'camera':camid,'plan_depth':False,'room_plan':rp,'styles':False,
   'slots_file':f'data/slots/{sf}.json','names':'slot-when-provisional',
   'sample':wheels[0] if wheels else None,'wheels':wheels,
   'slots':slots,
  }
  if m.get('light'): cfg['light_pages']='lossy'
  if not fhe: cfg.pop('frame_he')
  out=f'{R}/site/tools/tour/{key}.{style}.json'
  json.dump(cfg,open(out,'w'),ensure_ascii=False,indent=1)
  print(out, len(slots), wheels, {k:v['depth_m'] for k,v in slots.items()})
