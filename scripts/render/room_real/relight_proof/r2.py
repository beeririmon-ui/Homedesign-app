"""Round 2 (FB175): seller cut registered into the v5 outline, the blurred-in-outline placeholder for every object, the model call, and the fidelity gate per take.
python3.12 r2.py call <zone> <take>   |   python3.12 r2.py gate <zone> <take>"""
from rl import *
import base64,hashlib,fcntl,tempfile
CUT=dict(shelfL='shelfL',shelfR='amph',lamp='lamp',pitcher='jug',jar='jar')
ZONE=dict(shelf=dict(crop=[1190,420,1770,746],objs=['shelfL','shelfR']),table=dict(crop=[1500,585,2160,956],objs=['pitcher','jar']),lamp=dict(crop=[1670,348,2090,584],objs=['lamp'],src='r2-nohalo.png'),
  jar=dict(crop=[1600,640,2080,910],objs=['jar'],src='r2-table-pitcher.png'))   # take 2 of the table: the accepted pitcher of take 1 is in the input, only the jar is painted again
GATE=dict(dE=8.0,dL=6.0,iou=.92,pattern=.5)
def seller(k,img,M,cut=None):
  "the seller cut warped onto the object in img (ECC affine from the v5 box): BGR float, alpha bool, full frame"
  m=M[k];c=cv2.imread(C71+'cut/'+(cut or CUT[k])+'.png',-1);ys,xs=np.nonzero(c[...,3]>128);c=c[ys.min():ys.max()+1,xs.min():xs.max()+1];ys,xs=np.nonzero(m);b=[xs.min(),ys.min(),xs.max()+1,ys.max()+1];p=12
  r=cv2.copyMakeBorder(cv2.resize(c,(b[2]-b[0],b[3]-b[1]),interpolation=cv2.INTER_AREA),p,p,p,p,cv2.BORDER_CONSTANT,value=(0,0,0,0));crop=img[b[1]-p:b[3]+p,b[0]-p:b[2]+p]
  g1=cv2.cvtColor(crop,cv2.COLOR_BGR2GRAY).astype(np.float32);g0=cv2.cvtColor(r[...,:3],cv2.COLOR_BGR2GRAY).astype(np.float32);wm=np.eye(2,3,dtype=np.float32)
  try: _,wm=cv2.findTransformECC(g1,g0,wm,cv2.MOTION_AFFINE,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,200,1e-5),(cv2.erode(r[...,3],np.ones((5,5),np.uint8))>128).astype(np.uint8)*255,5)
  except cv2.error: wm=np.eye(2,3,dtype=np.float32)
  rw=cv2.warpAffine(r,wm,(r.shape[1],r.shape[0]),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP);S=np.zeros(img.shape,np.float32);A=np.zeros(img.shape[:2],bool)
  S[b[1]-p:b[3]+p,b[0]-p:b[2]+p]=rw[...,:3];A[b[1]-p:b[3]+p,b[0]-p:b[2]+p]=rw[...,3]>128;return S,A
def mblur(x,f,s): return cv2.GaussianBlur(x*f[...,None],(0,0),s)/np.maximum(cv2.GaussianBlur(f,(0,0),s),1e-3)[...,None]
def placeholder(img,a5,M,objs):
  "every object leaves the input: inside its v5 outline, the seller cut (registered on v5) blurred 6 px: the seller's own colours and where its patches lie, no detail, no pasted pixels"
  out=img.copy()
  for k in objs:
    S,A=seller(k,a5,M);f=(A&M[k]).astype(np.float32);out[M[k]]=mblur(S,f,6)[M[k]].clip(0,255).astype(np.uint8)
  return out
def band(x,lo=3,hi=12): return cv2.GaussianBlur(x,(0,0),lo)-cv2.GaussianBlur(x,(0,0),hi)
def gate(img,a5,M,objs):
  "against the seller cut: mean colour dE76 and dL over the object, outline IoU against the v5 outline, correlation of the 3-12 px band (low/mid frequencies) with the seller"
  import fidelity_seg as fs
  out={}
  for k in objs:
    S,A=seller(k,a5,M);inn=cv2.erode((A&M[k]).astype(np.uint8),np.ones((7,7),np.uint8))>0;l0,l1=lab(S)[inn].mean(0),lab(img)[inn].mean(0)
    s0=fs.seg(a5,k,M,a5);s=fs.seg(img,k,M,a5);iou=float((s&s0).sum()/max((s|s0).sum(),1));g=lambda x: cv2.cvtColor(x.clip(0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32)
    w0=np.nonzero(s0.any(0))[0];w1=np.nonzero(s.any(0))[0];h0=np.nonzero(s0.any(1))[0];h1=np.nonzero(s.any(1))[0]
    r=dict(dE76=round(float(np.linalg.norm(l0-l1)),1),dL=round(float(l1[0]-l0[0]),1),dab=round(float(np.hypot(l0[1]-l1[1],l0[2]-l1[2])),1),outline_iou=round(iou,3),
      pattern_corr_seller=round(float(np.corrcoef(band(g(S))[inn],band(g(img))[inn])[0,1]),3),width_ratio=round(float((w1.max()-w1.min()+1)/(w0.max()-w0.min()+1)),3),height_ratio=round(float((h1.max()-h1.min()+1)/(h0.max()-h0.min()+1)),3))
    r['fails']=[n for n,ok in (('dE',r['dE76']<=GATE['dE']),('dL',abs(r['dL'])<=GATE['dL']),('iou',r['outline_iou']>=GATE['iou']),('pattern',r['pattern_corr_seller']>=GATE['pattern'])) if not ok];out[k]=r
  return out
if __name__=='__main__':
  import rl_prompts as P
  mode,zone,take=sys.argv[1:4];Z=ZONE[zone];q=Z['crop'];a5=cv2.imread(O+'mb1--v5.png');M=now_masks()
  if mode=='call':
    sys.path.insert(0,R+'scripts/render');import gemini_run as g
    L=R+'status/render-ledger.json';LOCK=SC+'ledger.lock';CAP=.50;PRE='FB175-r2-';PD=R+'assets/prompts/fb175-relight-2027-01-01/'
    def led(lid,cap=False,**kw):
      with open(LOCK,'a') as lk:
        fcntl.flock(lk,fcntl.LOCK_EX);d=json.load(open(L));J=d['jobs'];s=sum(x.get('cost_usd',0) for k,x in J.items() if k.startswith(PRE))
        if cap:
          if s+kw['cost_usd']>CAP: raise SystemExit(f'CAP: {s:.4f} spent')
          if lid in J: raise SystemExit('exists '+lid)
        J.setdefault(lid,{}).update(kw);J[lid]['updated']=g.now();d['spent_usd']=g.spent(J)
        fd,t=tempfile.mkstemp(dir=os.path.dirname(L),prefix='.ledger-')
        with os.fdopen(fd,'w') as f: f.write(json.dumps(d,ensure_ascii=False,indent=1)+'\n')
        os.chmod(t,0o644);os.replace(t,L);return round(sum(x.get('cost_usd',0) for k,x in J.items() if k.startswith(PRE)),4)
    def jpg(im,qu=95): return dict(type='image',mime_type='image/jpeg',data=base64.b64encode(cv2.imencode('.jpg',im,[1,qu])[1].tobytes()).decode())
    def ref(n):
      c=cv2.imread(C71+'cut/'+n+'.png',-1);al=c[...,3:].astype(np.float32)/255;im=(c[...,:3]*al+255*(1-al)).astype(np.uint8);s=768/max(im.shape[:2])
      return jpg(cv2.copyMakeBorder(cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA),40,40,40,40,cv2.BORDER_CONSTANT,value=(255,255,255)),92)
    src=cv2.imread(W+Z['src']) if 'src' in Z else a5;im=placeholder(src,a5,M,Z['objs'])[q[1]:q[3],q[0]:q[2]];cv2.imwrite(f'{W}in-r2-{zone}-{take}.jpg',im,[1,92]);z=2048/im.shape[1];im=cv2.resize(im,(2048,round(im.shape[0]*z)),interpolation=cv2.INTER_CUBIC)
    prompt=P.R2[f'{zone}-{take}'];refs=[CUT[k] for k in Z['objs']];lid=f'{PRE}{zone}-{take}';model=g.CFG['models']['nano-banana-2']['id'];pr=g.CFG['prices_usd'][model];usd=round(pr['out']['2K']+(2000+1500*len(refs))*pr['in_per_mtok']/1e6,4)
    json.dump(dict(id=lid,model=model,size='2K',aspect='16:9',crop=q,input=('mb1--v5.png' if 'src' not in Z else 'relight/'+Z['src']+' (mb1--v5 with: lamp zone = the halo taken off the wall in code, r2_lamp_a.py; jar zone = the accepted pitcher of r2-table-1)')+' crop, x%.3f to 2048 wide; every object of the zone replaced by a placeholder: the seller cut blurred 6 px inside the v5 outline'%z,
      references=[f'$HD_SCRATCH/collage71/cut/{n}.png on white (seller cut-out)' for n in refs],prompt=prompt,seed=None,approval='owner 2027-01-01 (FB173 room budget); FB175 relight proof round 2, cap $0.50'),open(f'{PD}r2-{zone}-{take}.json','w'),indent=1,ensure_ascii=False)
    tot=led(lid,cap=True,state='sending',model=model,cost_usd=usd,attempts=1,started=g.now(),stage='fb175-relight-proof-r2',approval='owner 2027-01-01, FB173 room budget; FB175 relight proof round 2 cap 0.50',prompt_sha=hashlib.sha256(prompt.encode()).hexdigest()[:16],note=f'mediterranean master MB1 relight proof round 2 {zone}')
    try: out,_=g.call(model,dict(model=model,input=[jpg(im)]+[ref(n) for n in refs]+[dict(type='text',text=prompt)],response_modalities=['image'],response_format=dict(type='image',aspect_ratio='16:9',image_size='2K')))
    except Exception as ex:
      mm=getattr(ex,'read',lambda:b'')();led(lid,state='failed',cost_usd=0,note=g._redact(str(mm[:200])));print('ERR',type(ex).__name__,g._redact(str(ex)[:200]),g._redact(str(mm[:300])));raise SystemExit(1)
    if not out: led(lid,state='failed',cost_usd=0,note='no image in the answer');raise SystemExit('no image')
    open(f'{W}r2-{zone}-{take}.png','wb').write(out);led(lid,state='generated',output=f'$HD_SCRATCH/collage71/paint-med/relight/r2-{zone}-{take}.png',finished=g.now());print('ok',lid,usd,'total',tot)
  from back import back
  base=cv2.imread(W+Z['src']) if 'src' in Z else a5
  out,reg,info=back(f'{W}r2-{zone}-{take}.png',q,base,Z['objs'],grow=5,fe=2.0);cv2.imwrite(f'{W}r2-{zone}-{take}-back.png',out);G=gate(reg,a5,M,Z['objs']);print(info);[print(k,v) for k,v in G.items()]
  json.dump(dict(back=info,gate=G,limits=GATE),open(f'{W}r2-gate-{zone}-{take}.json','w'),indent=1)
  b=cv2.imread(f'{W}r2-{zone}-{take}.png');cv2.imwrite(f'{W}t_r2_{zone}{take}.jpg',cv2.resize(b,None,fx=.7,fy=.7,interpolation=cv2.INTER_AREA),[1,88])
