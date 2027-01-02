"""Whole room with the round-2 method (FB175, 2027-01-02). One zone = one 2K edit of a crop of the CURRENT frame (relight/room-<view>.png): every hard product of the zone
leaves the input (placeholder blurred in its outline, from the seller cut where there is one), the model photographs it again with the surfaces round it, the take is registered,
tone matched and returned as a soft patch (objects + about 45 px of surroundings), then gated. python3.12 room.py call|ret <view> <zone> <take>
Ledger under flock, prefix FB175-room-, hard cap $1.25."""
from rl import *
import base64,hashlib,fcntl,tempfile
from r2 import seller,mblur,band,CUT as CUT0
import fidelity_seg as fs
CUT=dict(CUT0,lampR='lamp',lampL='lamp',sill='sill1',nvase='amph',mag='mag');CAP=1.25;PRE='FB175-room-';PD=R+'assets/prompts/fb175-relight-2027-01-01/'
GATE=dict(dE=8.0,dL=6.0,iou=.92,pattern=.5,lit_lamp=dict(dL_min=-12.0,dL_max=6.0,dab=8.0))
Z=dict(mb1=dict(
 lampR=dict(crop=[1670,348,2090,584],objs=['lampR'],grow=45),
 lampL=dict(crop=[798,402,1218,638],objs=['lampL'],grow=45),
 shelf=dict(crop=[1190,420,1770,746],objs=['shelfL','shelfR'],grow=45),
 rtable=dict(crop=[1500,585,2160,956],objs=['jar','candles'],own=['candles'],keep=['pitcher'],grow=40),
 left=dict(crop=[530,540,1130,878],objs=['sill','nvase','tray'],own=['tray'],grow=40),
 fixR=dict(crop=[1100,330,2200,949],objs=['shelfL','jar','lampR'],grow=40,erase=10),
 oneLamp=dict(crop=[1604,321,2155,631],objs=['lampR'],grow=7,fe=2.5,erase=6,shade=True),
 oneVase=dict(crop=[1084,433,1518,677],objs=['shelfL'],grow=18,fe=3,erase=12,shade=True),
 oneJar=dict(crop=[1729,772,2085,972],objs=['jar'],grow=10,fe=2.5,erase=9,shade=True),
 fixRlamp=dict(crop=[1100,330,2200,949],objs=['lampR'],grow=40),
 fixR2=dict(crop=[1100,330,2200,949],objs=['shelfL','jar'],keep=['pitcher','shelfR'],grow=40,erase=10),
 fixLlamp=dict(crop=[420,300,1300,795],objs=['lampL'],grow=40),
 fixL=dict(crop=[420,300,1300,795],objs=['sill','nvase','lampL'],grow=40,erase=10),
 corner=dict(crop=[1930,400,2492,1400],aspect='9:16',objs=[],boxes=dict(mag=[2140,1020,2390,1352],shade=[1955,428,2230,585],pole=[2074,585,2112,1225],foot=[2005,1212,2168,1288]),whole=True)))
def cur(view): return W+f'room-{view}.png'
def masks(view): return {k:v>0 for k,v in np.load(W+f'masks-{view}.npz').items()}
def base5(view): return cv2.imread(O+dict(mb1='mb1--v5.png',mb0='mb0--v7.png')[view])
def place(img,view,zone,M):
  "the input: every object of the zone as a placeholder. Seller cut blurred 6 px in the outline; 'own' objects (no cut at this angle) and boxes: the frame's own pixels blurred"
  z=Z[view][zone];out=img.copy();a5=base5(view)
  if z.get('erase'):      # the take's own object may be larger than the true outline: the wall closes over it first
    er=np.zeros(img.shape[:2],np.uint8)
    for k in z['objs']: er|=cv2.dilate((M[k]|(fs.seg(img,k,M) if z.get('shade') else M[k])).astype(np.uint8),np.ones((2*z['erase']+1,2*z['erase']+1),np.uint8))
    out=cv2.inpaint(out,er*255,5,cv2.INPAINT_TELEA)
  for k in z['objs']:
    m=M[k]
    if k in z.get('own',[]): f=m.astype(np.float32);out[m]=mblur(img.astype(np.float32),f,4)[m].clip(0,255).astype(np.uint8)
    else:
      S,A=seller(k,a5,M,CUT[k]) if view=='mb1' else seller_ref(k,view,M);f=(A&m).astype(np.float32);P=mblur(S,f,6)
      if z.get('shade'):       # the placeholder carries the light of the object it replaces: times the take's low-frequency luminance over its own (18 % of the width)
        ys,xs=np.nonzero(m);sg=max(.18*(xs.max()-xs.min()+1),6.);core=cv2.erode((fs.seg(img,k,M)&m).astype(np.uint8),np.ones((5,5),np.uint8)).astype(np.float32);mf=m.astype(np.float32)
        lt=cv2.GaussianBlur(lab(img)[...,0]*core,(0,0),sg)/np.maximum(cv2.GaussianBlur(core,(0,0),sg),1e-3);lp=cv2.GaussianBlur(lab(P)[...,0]*mf,(0,0),sg)/np.maximum(cv2.GaussianBlur(mf,(0,0),sg),1e-3);P=P*np.clip(lt/np.maximum(lp,1),.5,1.5)[...,None]
      out[m]=P[m].clip(0,255).astype(np.uint8)
  for k,b in z.get('boxes',{}).items():
    sg=dict(mag=5,shade=6,pole=3,foot=4)[k];bl=cv2.GaussianBlur(img,(0,0),sg);fe=np.zeros(img.shape[:2],np.float32);fe[b[1]:b[3],b[0]:b[2]]=1;fe=cv2.GaussianBlur(fe,(0,0),3)[...,None];out=(bl*fe+out*(1-fe)).astype(np.uint8)
  return out
def alpha(view,zone,M,shape):
  z=Z[view][zone];q=z['crop'];A=np.zeros(shape,np.float32)
  if z.get('whole'): A[q[1]+30:q[3]-30,q[0]+30:q[2]-30]=1;A=cv2.GaussianBlur(A,(0,0),12)
  else:
    g=z['grow']
    for k in z['objs']: A=np.maximum(A,(cv2.dilate(M[k].astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*g+1,2*g+1)))>0).astype(np.float32))
    box=np.zeros(shape,np.float32);box[q[1]+18:q[3]-18,q[0]+18:q[2]-18]=1;A=cv2.GaussianBlur(A*box,(0,0),z.get('fe',14))
    for k in z.get('keep',[]): A*=1-cv2.GaussianBlur(cv2.dilate(M[k].astype(np.uint8),np.ones((5,5),np.uint8)).astype(np.float32),(0,0),1.5)      # an accepted neighbour keeps its pixels
  return A
def ret(view,zone,take,src=None):
  "register the take on the current frame, tone match away from the repainted parts, return the soft patch"
  z=Z[view][zone];q=z['crop'];M=masks(view);c0=cv2.imread(src or cur(view));w,h=q[2]-q[0],q[3]-q[1];b=cv2.resize(cv2.imread(f'{W}room-{view}-{zone}-{take}.png'),(w,h),interpolation=cv2.INTER_AREA).astype(np.float32);c=c0[q[1]:q[3],q[0]:q[2]].astype(np.float32)
  A=alpha(view,zone,M,c0.shape[:2]);free=((A[q[1]:q[3],q[0]:q[2]]<.02)).astype(np.uint8)*255
  if z.get('whole'):
    free[:]=255
    for bb in z['boxes'].values(): free[max(bb[1]-q[1]-8,0):bb[3]-q[1]+8,max(bb[0]-q[0]-8,0):bb[2]-q[0]+8]=0
  g0=cv2.cvtColor(c.astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32);g1=cv2.cvtColor(b.astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32);wm=np.eye(2,3,dtype=np.float32)
  cc,wm=cv2.findTransformECC(g0,g1,wm,cv2.MOTION_AFFINE,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,300,1e-6),free,5);b=cv2.warpAffine(b,wm,(w,h),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REFLECT)
  f=(free>0).astype(np.float32)[...,None];tone=np.clip(cv2.GaussianBlur(c*f,(0,0),40)/np.maximum(cv2.GaussianBlur(b*f,(0,0),40),1e-3),.82,1.18);b=(b*tone).clip(0,255)
  reg=c0.astype(np.float32).copy();reg[q[1]:q[3],q[0]:q[2]]=b;out=(reg*A[...,None]+c0*(1-A[...,None])).clip(0,255).astype(np.uint8)
  info=dict(ecc=round(float(cc),4),shift=[round(float(wm[0,2]),2),round(float(wm[1,2]),2)],scale=[round(float(wm[0,0]),4),round(float(wm[1,1]),4)],diff_in_free_area=round(float(np.abs(b-c).mean(2)[free>0].mean()),2),tone_min=round(float(tone.min()),3),tone_max=round(float(tone.max()),3))
  return out,reg.clip(0,255).astype(np.uint8),info
def gate1(k,img,view,M,lit=False,own_ref=None):
  a5=base5(view);m=M[k]
  if own_ref is None: S,A=seller(k,a5,M,CUT[k]) if view=='mb1' else seller_ref(k,view,M)
  else: S,A=own_ref.astype(np.float32),m
  inn=cv2.erode((A&m).astype(np.uint8),np.ones((5,5),np.uint8))>0;l0,l1=lab(S)[inn].mean(0),lab(img)[inn].mean(0);g=lambda x: cv2.cvtColor(x.clip(0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32)
  s0=fs.seg(a5,k,M,a5,view);s=fs.seg(img,k,M,a5,view);w0=np.nonzero(s0.any(0))[0];w1=np.nonzero(s.any(0))[0];h0=np.nonzero(s0.any(1))[0];h1=np.nonzero(s.any(1))[0]
  r=dict(dE76=round(float(np.linalg.norm(l0-l1)),1),dL=round(float(l1[0]-l0[0]),1),dab=round(float(np.hypot(l0[1]-l1[1],l0[2]-l1[2])),1),outline_iou=round(float((s&s0).sum()/max((s|s0).sum(),1)),3),
    pattern_corr=round(float(np.corrcoef(band(g(S))[inn],band(g(img))[inn])[0,1]),3) if inn.sum()>200 else None,width_ratio=round(float((w1.max()-w1.min()+1)/(w0.max()-w0.min()+1)),3),height_ratio=round(float((h1.max()-h1.min()+1)/(h0.max()-h0.min()+1)),3),against='seller cut' if own_ref is None else 'the frame before')
  L=GATE['lit_lamp'];chk=[('dL',L['dL_min']<=r['dL']<=L['dL_max']),('dab',r['dab']<=L['dab'])] if lit else [('dE',r['dE76']<=GATE['dE']),('dL',abs(r['dL'])<=GATE['dL'])]
  chk+=[('iou',r['outline_iou']>=GATE['iou'])]+([('pattern',r['pattern_corr']>=GATE['pattern'])] if r['pattern_corr'] is not None and not lit else [])
  r['fails']=[n for n,ok in chk if not ok];return r
def led(lid,cap=False,**kw):
  sys.path.insert(0,R+'scripts/render');import gemini_run as g
  L=R+'status/render-ledger.json'
  with open(SC+'ledger.lock','a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX);d=json.load(open(L));J=d['jobs'];s=sum(x.get('cost_usd',0) for k,x in J.items() if k.startswith(PRE))
    if cap:
      if s+kw['cost_usd']>CAP: raise SystemExit(f'CAP: {s:.4f} spent')
      if lid in J: raise SystemExit('exists '+lid)
    J.setdefault(lid,{}).update(kw);J[lid]['updated']=g.now();d['spent_usd']=g.spent(J)
    fd,t=tempfile.mkstemp(dir=os.path.dirname(L),prefix='.ledger-')
    with os.fdopen(fd,'w') as f: f.write(json.dumps(d,ensure_ascii=False,indent=1)+'\n')
    os.chmod(t,0o644);os.replace(t,L);return round(sum(x.get('cost_usd',0) for k,x in J.items() if k.startswith(PRE)),4)
def jpg(im,qu=95): return dict(type='image',mime_type='image/jpeg',data=base64.b64encode(cv2.imencode('.jpg',im,[1,qu])[1].tobytes()).decode())
def cutref(n,flip=False):
  c=cv2.imread(C71+'cut/'+n+'.png',-1);c=c[:,::-1] if flip else c;al=c[...,3:].astype(np.float32)/255;im=(c[...,:3]*al+255*(1-al)).astype(np.uint8);s=768/max(im.shape[:2])
  return cv2.copyMakeBorder(cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA),40,40,40,40,cv2.BORDER_CONSTANT,value=(255,255,255))
def call(view,zone,take,prompt,refs,refnote,src=None,size='2K',tag='room',stage='fb175-room',appr='owner 2027-01-01 (FB173 room budget); FB175 whole room, cap $1.25',pd=None):
  sys.path.insert(0,R+'scripts/render');import gemini_run as g
  z=Z[view][zone];q=z['crop'];M=masks(view);img=cv2.imread(src or cur(view));im=place(img,view,zone,M)[q[1]:q[3],q[0]:q[2]];cv2.imwrite(f'{W}in-room-{view}-{zone}-{take}.jpg',im,[1,90]);asp=z.get('aspect','16:9')
  big=(2048,round(im.shape[0]*2048/im.shape[1])) if asp=='16:9' else (round(im.shape[1]*2048/im.shape[0]),2048);im=cv2.resize(im,big,interpolation=cv2.INTER_CUBIC)
  lid=f'{PRE}{view}-{zone}-{take}';model=g.CFG['models']['nano-banana-2']['id'];pr=g.CFG['prices_usd'][model];usd=round(pr['out'][size]+(2000+1500*len(refs))*pr['in_per_mtok']/1e6,4)
  json.dump(dict(id=lid,model=model,size=size,aspect=asp,crop=q,input=f'the current frame of {view} ({os.path.basename(src or cur(view))} at the time of the call), crop to 2048 on the long side; placeholders: '+', '.join(z['objs']+list(z.get('boxes',{}))),
    references=refnote,prompt=prompt,seed=None,approval=appr),open(f'{pd or PD}{tag}-{view}-{zone}-{take}.json','w'),indent=1,ensure_ascii=False)
  tot=led(lid,cap=True,state='sending',model=model,cost_usd=usd,attempts=1,started=g.now(),stage=stage,approval=appr,prompt_sha=hashlib.sha256(prompt.encode()).hexdigest()[:16],note=f'mediterranean master {view} whole room {zone}')
  try: out,_=g.call(model,dict(model=model,input=[jpg(im)]+[jpg(r,92) for r in refs]+[dict(type='text',text=prompt)],response_modalities=['image'],response_format=dict(type='image',aspect_ratio=asp,image_size=size)))
  except Exception as ex:
    mm=getattr(ex,'read',lambda:b'')();led(lid,state='failed',cost_usd=0,note=g._redact(str(mm[:200])));print('ERR',type(ex).__name__,g._redact(str(ex)[:200]),g._redact(str(mm[:300])));raise SystemExit(1)
  if not out: led(lid,state='failed',cost_usd=0,note='no image in the answer');raise SystemExit('no image')
  open(f'{W}room-{view}-{zone}-{take}.png','wb').write(out);led(lid,state='generated',output=f'$HD_SCRATCH/collage71/paint-med/relight/room-{view}-{zone}-{take}.png',finished=g.now());print('ok',lid,usd,'total',tot)
