import json,os,hashlib,datetime,shutil,cv2,numpy as np
from wall import SETS,W
R='/home/user/homedesign-app/'; now=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'); G=json.load(open(W+'gates2.json')); KEY='FOR-QA-WALLS68-R2'; PR='assets/prompts/walls-stills-2026-12-30/WS30-'
def wr(p,o): json.dump(o,open(p+'.tmp','w'),indent=1,ensure_ascii=False); os.replace(p+'.tmp',p)
sha=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest()
QP=R+'docs/qa/mock68-render-inputs-2026-12-30.json'; Q=json.load(open(QP)); SP=R+'assets/renders/stills-2026-12-30b/manifest.json'; S=json.load(open(SP)); QA=json.load(open(R+'docs/qa/walls68-qa-2026-12-30.json')); V={r['id']:r for r in QA['rows']}
FIX={'A':'כל 7 הצלחות עם השפה המגולפת של 10" ובגוון אחד; הצל נופל שמאלה ולמטה והאור על הצלחות מימין, כמו בחדר','B':'צילום חדש: 14 גלים רכים ורחבים סביב השפה, קו מתאר גלי, קווים קטנים רק בקצה; אותו תיקון צל','C':'הצל נופל שמאלה ולמטה; הצלחות לא השתנו','S5':'הצל בבוהו הוחלש ל-60%; הצלחות לא השתנו','M3':'העוגן צולם מחדש: רפיה פרועה בשתי שכבות וקצוות לא אחידים; השבר הכהה בסל 37 ירד; הצל הוחלש'}
REC={'A':['sheet4'],'B':['B-t3'],'C':['sheet3'],'S5':['sheet1','sheet2'],'M3':['sheet2','M55-t3']}
M={}
for w in Q['manifests_to_wire']:
    if 'mediterranean' in w['manifest']: continue
    m=json.load(open(R+w['manifest'])); np_=w['manifest'].replace('walls68-','walls68r2-'); assert not os.path.exists(R+np_); m['previous']=w['manifest']; m['id']+='-r2'; M[w['site_config']]=(m,np_); w['previous']=w['manifest']; w['manifest']=np_
for e in Q['entries']:
    i=e['step'].split('-')[1].replace('r2',''); v=V['wall-'+i]
    if i=='MED': e.update(verdict=v['verdict'],qa='docs/qa/walls68-qa-2026-12-30.json'); continue
    cid=e['product']; 
    for k,x in (('layer','layer'),('shadow','shadow')):
        d=e[k][:-4]+'--v2.png'; assert not os.path.exists(R+d); shutil.copyfile(W+f'wall/{i}-{x}.png',R+d); e.setdefault('previous',{})[k]=e[k]; e[k]=d
    e['previous']['verdict']=v['verdict']; e['round']=2; e['fix']=FIX[i]; e['verdict']=None; e['qa']='waits on QA round 2'
    if i=='M3': e['hold']='המעצב צריך לאשר מחדש את ההרכב של 3Combination: 55×45, 37, 25'; e['note']='נשאר על 3Combination (CJJT147992703CX): 55×45 סגלגל, 37 ו-25'
    if i in('A','B','M3'):
        old=e['still']; st=old[:-5]+'--v2.webp'; assert not os.path.exists(R+st); cv2.imwrite(R+st,cv2.imread(W+f'wall/{i}-still.png'),[cv2.IMWRITE_WEBP_QUALITY,90]); e['previous']['still']=old; e['still']=st
        r=next(x for x in S['stills'] if x['layer']==old); r['previous']=dict(layer=old,sha256=r['sha256'],verdict='fail'); r.update(layer=st,sha256=sha(R+st),version=2,prompt_records=[PR+k+'.json' for k in REC[i]],status=f'waits on QA ({KEY}); HD_PUBLIC=0'); r['check']=dict(supplier_pixels=G[i]['still'])
    m,_=M[f"site/tools/tour/{e['frame']}.json"]; z=m['wheels'][e['slot']]['sets'][cid]; g=G[i]; L=cv2.imread(R+e['layer'],-1); sh=cv2.imread(R+e['shadow'],0); base=m['paths_from'].rstrip('/')
    z.update(layer=os.path.relpath(e['layer'],base),shadow=os.path.relpath(e['shadow'],base),studio=e['still'],bbox_px=g['bbox'],alpha_px=int((L[...,3]>0).sum()),alpha_255_px=int((L[...,3]==255).sum()),shadow_px=int((sh<255).sum()),edge_gates=dict(jag=g['jag']),rnd2=dict(changed_outside=g['rnd2_px_outside'],overlap_with_other_slots_px=g['overlap_px']),supplier_pixels=dict(still=g['still'],room_x3=g['room_x3']),prompt_records=[PR+k+'.json' for k in REC[i]],hold=e['hold'],note=e['note'],fix=FIX[i],qa='waits on QA round 2')
    for p,q in zip(z['pieces'],SETS[i]['items']): p['face']=q[0]
for m,p in M.values(): wr(R+p,m)
r=next(x for x in S['stills'] if x['still']=='still-s30-x-tassel-curtain'); d='assets/renders/stills-2026-12-30b/stills/still-s30-x-tassel-curtain--v3.webp'; assert not os.path.exists(R+d); im=cv2.imread(W+'st/out/x-tassel-curtain-v3.png'); cv2.imwrite(R+d,im,[cv2.IMWRITE_WEBP_QUALITY,90]); q=json.load(open(W+'st/out/curtain-diamond.json'))
r['previous']=dict(layer=r['layer'],sha256=r['sha256'],verdict='fail'); r.update(layer=d,sha256=sha(R+d),version=3,source='our own shot of the sister curtain curtain-diamond (same CJ listing, same cloth and tassels); the lace band was replaced in code by its own plain cloth',prompt_records=[PR+'curtain-diamond.json'],used_take=PR+'curtain-diamond.json',post=dict(tool='scripts/render/walls68/plain.py'),note='shrinking the old tassels in code left visible patches; the sister shot has tassels at the size QA named as the target',answers='tassels at the size of the curtain-diamond still (about 60% of before), cloth unchanged',status=f'waits on QA ({KEY}); HD_PUBLIC=0',check=dict(supplier_pixels=G['x-tassel-curtain-v3']['pix'],backdrop_lab=q['bg'],height_over_width_seen=q['hw'],fill=q['fill'],centre=q['centre'],rmax=q['rmax'],shadow_right_left=q['shadow_R_L']))
for x in S['stills']:
    v=V.get(x['still'].replace('still-','')) or next((t for t in QA['rows'] if t.get('still') and x['still'].endswith(t['still'].split('/')[-1].replace('.webp','').replace('--v2',''))),None)
    if v and not x.get('previous'): x['status']=f"{v['verdict']}, docs/qa/walls68-qa-2026-12-30.json"
J={k:v for k,v in json.load(open(R+'status/render-ledger.json'))['jobs'].items() if k.startswith('WS30-')}; usd=round(sum(v['cost_usd'] for v in J.values()),4); S.update(updated=now,images=len(J),spend_usd=usd,qa=KEY); wr(SP,S)
Q['stills']=[dict(still=s['still'],layer=s['layer'],replaces=(s.get('replaces') or {}).get('layer'),previous=(s.get('previous') or {}).get('layer')) for s in S['stills']]; Q['spend']=dict(calls=len(J),usd=usd); Q['updated']=now; Q['status']='round 2 after docs/qa/walls68-qa-2026-12-30: A, B, C, S5, M3 and 4 stills wait on QA again; MED passed with a note'
Q['for_designer']=dict(sheet='assets/renders/stills-2026-12-30b/sheets/walls-bc-wider-2026-12-30.jpg',note='B and C at 72 and 66 cm, beside the same five true-size plates in a wide zigzag: 106 and 104 cm (48% and 47% of the 220 cm sofa). A proposal only: the layers are not in the entries',centres_cm=dict(B=[[-43,-3],[-21.5,13],[0,-3],[21.5,13],[43,-3]],C=[[-43,-3],[-21.5,11],[0,-3],[21.5,11],[43,-3]],origin='X -40, Z 147'))
Q['not_rendered']=[x for x in Q['not_rendered'] if 'bus' not in x['what']]+[dict(what='toy-cars-aliexpress-beech-bus-dark-wheels-10 (5 kids frames, 1 still)',why='it is an AliExpress item, not CJ: SKU 12000044144227186, last stock 25 read 2026-12-25, and AliExpress stock cannot be re-read now')]
wr(QP,Q); P=R+'status/render-fb148-verdicts.json'; v=json.load(open(P)); v[KEY]=dict(note='Round 2 of the walls: 5 wall layers and 4 stills. Rows with round 2 in docs/qa/mock68-render-inputs-2026-12-30.json',manifest='assets/renders/stills-2026-12-30b/manifest.json',rows=[e['step'] for e in Q['entries'] if e.get('round')==2],stills=[s['layer'] for s in S['stills'] if KEY in s['status']]); wr(P,v)
def lb(t,s): cv2.putText(t,s,(12,34),0,.8,(255,255,255),5,16); cv2.putText(t,s,(12,34),0,.8,(20,20,20),2,16); return t
z=lambda k,s,d='wall':lb(cv2.resize(cv2.imread(W+f'{d}/{k}-frame.png'),(1360,765),interpolation=cv2.INTER_AREA),s)
os.makedirs(R+'assets/renders/stills-2026-12-30b/sheets',exist_ok=True); w=np.vstack([np.hstack([z('B','B now, 72 cm'),z('Bw','B wider, 106 cm')]),np.hstack([z('C','C now, 66 cm'),z('Cw','C wider, 104 cm')])]); cv2.imwrite(R+Q['for_designer']['sheet'],w,[1,90]); cv2.imwrite(W+'contact-walls-bc-wider.jpg',w,[1,90])
B={'A':(820,480,1500,862),'B':(790,480,1470,862),'C':(790,480,1470,862),'S5':(1340,480,2020,862),'M3':(1400,500,2080,882)}; c=lambda d,k:cv2.resize(cv2.imread(W+f'{d}/{k}-frame.png')[B[k][1]:B[k][3],B[k][0]:B[k][2]],(1360,764),interpolation=cv2.INTER_CUBIC)
t=lambda p,s:lb(cv2.copyMakeBorder(cv2.resize(cv2.imread(p),(764,764)),0,0,298,298,cv2.BORDER_REPLICATE),s)
cv2.imwrite(W+'contact-walls-r2.jpg',np.vstack([np.hstack([lb(c('wall1',k),k+' round 1'),lb(c('wall',k),k+' round 2')]) for k in B]+[np.hstack([t(W+'st/out/x-tassel-curtain.png','tassel round 1'),t(W+'st/out/x-tassel-curtain-v3.png','tassel round 2')])]),[1,88])
print(len(J),usd)
