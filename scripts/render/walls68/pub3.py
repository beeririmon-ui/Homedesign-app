import json,os,hashlib,datetime,shutil,subprocess,sys
R='/home/user/homedesign-app/'
for p in('scripts/render','assets/renders/tools/finish'): sys.path.insert(0,R+p)
import cv2,numpy as np
import fb148_edge as ED, fb158_lib as F, pasted_test as PT
from wall import SETS,W,compose
now=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'); rd=lambda p:json.load(open(R+p)); sha=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest()
def wr(p,o): json.dump(o,open(R+p+'.tmp','w'),indent=1,ensure_ascii=False); os.replace(R+p+'.tmp',R+p)
def px(p,k,m): q=json.loads(subprocess.run(['python3.12','-I','-B',R+'assets/renders/tools/stills/pixcheck.py',p,k,m],capture_output=True,text=True,env=dict(os.environ,HD_SCRATCH=W+'pix')).stdout); return dict(verdict=q['verdict'],photos=q['photos'],inliers=q['max_inliers'],ncc=(q.get('worst') or {}).get('ncc_hf'))
g3=lambda s:None if s is None else (cv2.cvtColor(s,cv2.COLOR_GRAY2RGB) if s.ndim==2 else s[...,2::-1])
def gates(i):
    q=SETS[i]; L=cv2.imread(W+f'wall/{i}-layer.png',-1); S=cv2.imread(W+f'wall/{i}-shadow.png',0); fr=F.frame(q['frame']); lay=[];ent=[];done=False
    for r in fr['rows']:
        if r['z']>=12.5 and not done: lay.append((cv2.cvtColor(L,cv2.COLOR_BGRA2RGBA),g3(S))); ent.append(dict(name='W68',slot='framed-art',product=q['card'])); done=True
        if r['slot'] in q['hide'] or F.im(r['layer']) is None: continue
        lay.append((cv2.cvtColor(F.im(r['layer']),cv2.COLOR_BGRA2RGBA),g3(F.im(r['shadow'])))); ent.append(dict(name=r['slot'],slot=r['slot'],product=r['product']))
    o=next(r for r in PT.run_test(dict(key=q['frame'],entries=ent,frame_box=(0,0,2720,1530)),F.im(fr['plate'])[...,2::-1].copy(),lay,[])['rows'] if r['layer']=='W68'); pt={k:o.get(k) for k in('score','fails','sharp_ratio','grain_ratio','edge_rows_x1','shadow_rows_x1')}
    f=cv2.imread(W+f'wall/{i}-frame.png'); b=np.clip(compose(q['frame'],(L*0,np.full_like(S,255)),q['hide']),0,255).round(); ys,xs=np.nonzero(L[...,3]); ov={r['slot']:n for r in fr['rows'] if r['slot'] not in q['hide'] and (n:=int(((F.im(r['layer'])[...,3]>12)&((L[...,3]>12)|(S<250))).sum()))}
    return dict(pasted=json.loads(json.dumps(pt,default=float)),jag=ED.jag(L),rnd2=dict(changed_outside=int((np.abs(b-f).max(2)>0)[~((L[...,3]>0)|(S<255))].sum()),overlap_with_other_slots_px=ov),bbox_px=[int(xs.min()),int(ys.min()),int(xs.max())+1,int(ys.max())+1],alpha_px=int((L[...,3]>0).sum()),alpha_255_px=int((L[...,3]==255).sum()),shadow_px=int((S<255).sum()),still=px(W+f'wall/{i}-still.png',i,W+f'wall/{i}-still-mask.png'))
G={i:gates(i) for i in('M3','Bw','Cw')}; [print(k,json.dumps(v)) for k,v in G.items()]
QP='docs/qa/mock68-render-inputs-2026-12-30.json'; Q=rd(QP); SP='assets/renders/stills-2026-12-30b/manifest.json'; S=rd(SP); DS='docs/qa/walls68-design-2026-12-30.md'
def cp(s,d): assert not os.path.exists(R+d),d; shutil.copyfile(W+s,R+d); return d
def pieces(i): return [dict(face=k,centre_cm=[X,Z],size_cm=[w,h]) for k,X,Z,w,h,_ in SETS[i]['items']]
def setrow(z,i,e,m,note):
    g=G[i]; z.update(layer=os.path.relpath(e['layer'],m['paths_from'].rstrip('/')),shadow=os.path.relpath(e['shadow'],m['paths_from'].rstrip('/')),studio=e['still'],**{k:g[k] for k in('bbox_px','alpha_px','alpha_255_px','shadow_px','rnd2','pasted')},edge_gates=dict(jag=g['jag']),pieces=pieces(i),supplier_pixels=dict(still=g['still']),note=note)
# 1. the Moroccan set, 12 cm to the left, off hold. The studio still does not change: the arrangement is the same
e=next(x for x in Q['entries'] if x['step']=='walls68-M3'); e['previous']=dict(layer=e['layer'],shadow=e['shadow'],earlier=e.get('previous')); 
for k,d in(('layer','layers'),('shadow','shadows')): e[k]=cp(f'wall/M3-{k}.png',e[k].replace('--v2.png','--v3.png'))
e.update(hold=None,round=3,approved_by_design=DS,qa='docs/qa/walls68-qa-r2-2026-12-30.md passed round 2; round 3 only moves the group',fix='כל הקבוצה זזה 12 ס"מ שמאלה לפי החלטת המעצב; הסלים, הגדלים והצילום לא השתנו',pasted=G['M3']['pasted']); 
w=next(x for x in Q['manifests_to_wire'] if 'boho' in x['site_config']); m=rd(w['manifest']); n=w['manifest'].replace('walls68r2-','walls68r3-'); assert not os.path.exists(R+n); m['previous']=w['manifest']; m['id']=m['id'].replace('-r2','-r3'); z=m['wheels']['framed-art']['sets'][e['product']]; setrow(z,'M3',e,m,e['note']); z.update(hold=None,fix=e['fix'],qa=e['qa']); wr(n,m); w['previous']=w['manifest']; w['manifest']=n
# 2. the wide B and C, prepared only
O=[]; mc=next(x for x in Q['manifests_to_wire'] if 'modern-country' in x['site_config']); m=rd(mc['manifest']); nm=mc['manifest'].replace('walls68r2-','walls68-wide-'); assert not os.path.exists(R+nm); M=dict(m,id='modern-country-living-room-walls68-wide',previous=mc['manifest'],note='PREPARED, NOT TO WIRE: the wide arrangement of B and C, waits for the owner. If approved, this file takes the place of '+mc['manifest']); M=json.loads(json.dumps(M))
for i in('Bw','Cw'):
    b=next(x for x in Q['entries'] if x['step']=='walls68-'+i[0]); c=json.loads(json.dumps({k:v for k,v in b.items() if k not in('previous','fix','round','verdict')})); base=f"assets/renders/living-room/modern-country/m0mc-2026-12-05/walls68/%s/M0-MC/framed-art/{b['product']}--wide.png"
    c.update(step='walls68-'+i,layer=cp(f'wall/{i}-layer.png',base%'layers'),shadow=cp(f'wall/{i}-shadow.png',base%'shadows'),action='replace',old_layer=b['layer'],old_shadow=b['shadow'],hold='awaiting_owner',qa='waits on QA',approved_by_design=DS,pasted=G[i]['pasted'],note={'Bw':'5 צלחות Ø20.3 ב-W, 106×36 ס"מ, 48% מהספה','Cw':'5 צלחות Ø18 ב-W, 104×32 ס"מ, 47% מהספה'}[i])
    st=f"assets/renders/stills-2026-12-30b/stills/still-w68-{b['product']}--wide.webp"; assert not os.path.exists(R+st); cv2.imwrite(R+st,cv2.imread(W+f'wall/{i}-still.png'),[cv2.IMWRITE_WEBP_QUALITY,90]); c['old_still']=b['still']; c['still']=st; O.append(c)
    setrow(M['wheels']['framed-art']['sets'][b['product']],i,c,M,c['note']); M['wheels']['framed-art']['sets'][b['product']].update(hold='awaiting_owner',qa='waits on QA')
    r=json.loads(json.dumps(next(x for x in S['stills'] if x['layer']==b['still']))); r.pop('previous',None); r.update(still=r['still']+'--wide',layer=st,sha256=sha(R+st),version=1,alternative_to=b['still'],hold='awaiting_owner',on_site_allowed=False,status='prepared alternative, waits on the owner and on QA; HD_PUBLIC=0',check=dict(supplier_pixels=G[i]['still'])); S['stills'].append(r)
wr(nm,M); Q['awaiting_owner']=dict(question='לאשר את הפריסה הרחבה של קירות B ו-C במקום החמישייה? ה-Bible (modern-country.md, פרק 13) קובע ל-B חמישייה, כ-80×80',design=DS,sheet=Q['for_designer']['sheet'],manifest=nm,rule='not applied: entries B and C stay as they are until the owner says yes',entries=O)
R2=rd('docs/qa/walls68-qa-r2-2026-12-30.json'); Q['updated']=S['updated']=now; Q['status']='QA round 2 passed (docs/qa/walls68-qa-r2-2026-12-30.md); round 3 moved the Moroccan set and took it off hold; the wide B and C are under awaiting_owner'; Q['counts'].update(on_hold=sum(bool(x['hold']) for x in Q['entries']),awaiting_owner=2,stills=len(S['stills'])-2); wr(QP,Q); wr(SP,S)
P=[x[k] for x in Q['entries']+O for k in('layer','shadow','still')]+[nm]+[x['manifest'] for x in Q['manifests_to_wire']]; print('missing',[p for p in P if not os.path.exists(R+p)],Q['counts'])
