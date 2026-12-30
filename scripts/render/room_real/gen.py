import sys,os,base64,hashlib,json,cv2
R='/home/user/homedesign-app/';sys.path.insert(0,R+'scripts/render');import gemini_run as g
S='/tmp/claude-0/s/413234451779/scratchpad/pilot/'
def call(name,imgs,prompt,mk='nano-banana-2',size='2K',ar='16:9',note=''):
  model=g.CFG['models'][mk]['id'];pr=g.CFG['prices_usd'][model];usd=round(pr['out'][size]+(1200*len(imgs)+800)*pr['in_per_mtok']/1e6,4);lid='FB170-'+name;L=R+'status/render-ledger.json'
  if g.Ledger(L).d['jobs'].get(lid,{}).get('state')=='generated': return print('exists',lid)
  parts=[]
  for i in imgs:
    im=cv2.imread(i);h,w=im.shape[:2];z=min(1,2720/max(h,w));im=cv2.resize(im,(int(w*z),int(h*z)),interpolation=cv2.INTER_AREA)
    parts.append(dict(type='image',mime_type='image/jpeg',data=base64.b64encode(cv2.imencode('.jpg',im,[1,94])[1].tobytes()).decode()))
  P=R+'assets/prompts/fb170-2026-12-31/';os.makedirs(P,exist_ok=True);json.dump(dict(id=lid,model=model,size=size,inputs=[os.path.relpath(i,S) if i.startswith(S) else os.path.relpath(i,R) for i in imgs],prompt=prompt,approval='FB170'),open(P+name+'.json','w'),indent=1,ensure_ascii=False)
  g.Ledger(L).set(lid,state='sending',model=model,cost_usd=usd,attempts=1,started=g.now(),stage='fb170',approval='FB170',prompt_sha=hashlib.sha256(prompt.encode()).hexdigest()[:16],note=note or name)
  try: img,_=g.call(model,dict(model=model,input=parts+[dict(type='text',text=prompt)],response_modalities=['image'],response_format=dict(type='image',aspect_ratio=ar,image_size=size)))
  except Exception as e:
    m=getattr(e,'read',lambda:b'')();g.Ledger(L).set(lid,state='failed',cost_usd=0,note=g._redact(str(m[:200])));return print('ERR',type(e).__name__,g._redact(str(m[:300])))
  open(S+name+'.png','wb').write(img);g.Ledger(L).set(lid,state='generated',output='$HD_SCRATCH/pilot/'+name+'.png',finished=g.now());print('ok',lid,usd)
