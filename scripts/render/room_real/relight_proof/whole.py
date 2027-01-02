"""FB177: ONE whole-frame call for MB1 in the early structure, with the room's brief (assets/prompts/briefs/med-master.md); the Light section is read from the brief and quoted verbatim.
python3.12 whole.py boards | call <take> | judge <take>"""
from room import *
BR=R+'assets/prompts/briefs/med-master.md';PD7=R+'assets/prompts/fb177-2027-01-02/';PRE7='FB177-whole-';CAP7=.90
def sec(n): s=open(BR).read();return s.split(f'<!-- {n}-BEGIN -->')[1].split(f'<!-- {n}-END -->')[0].strip()
HEAD=("Photorealistic interior photograph made from this render. Keep the camera, the perspective, the room and every edge of the input exactly: the window niche with its arch, the window frame, the shutters, the plaster sill, "
 "the plaster ledge across the bed wall, the ceiling beams, the wooden headboard, the bed, both bedside tables and the diagonal floor tiles stay exactly where they are and the same size. "
 "Each product in the input is a placeholder: render it as the real product of its reference, in exactly that place and at that size, never larger, photographed in this room's light. Add nothing else.")
CAM="Eye height 1.05 m, 24 mm full-frame, level, no tilt or roll, all verticals vertical, looking across the bed toward the bed wall with the window at the left. Everything sharp, no depth of field, no grain, no vignette."
REFS="References: image 2 is a board of product photos numbered 1 to 8, image 3 a board numbered 9 and 10. They show what each product is: its form, material, pattern and colour. They were taken in a studio under flat front light: never copy their light or their white ground."
END="Every product's colour, shape, proportions, material, pattern and number of pieces exactly as its reference; plaster, floor, wood and textiles exactly as the input."
def prompt(extra=''): return '\n\n'.join([HEAD,sec('ROOM')+' '+CAM,sec('LIGHT'),REFS+'\n'+sec('PRODUCTS-MB1'),(extra+'\n' if extra else '')+END+' '+sec('NOT')])
def board(items,cell=560):
  t=[]
  for n,name in items:
    c=cv2.imread(C71+'cut/'+name+'.png',-1);al=c[...,3:].astype(np.float32)/255;im=(c[...,:3]*al+255*(1-al)).astype(np.uint8);s=(cell-110)/max(im.shape[:2]);im=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)
    p=np.full((cell,cell,3),255,np.uint8);y=(cell-im.shape[0])//2+20;x=(cell-im.shape[1])//2;p[y:y+im.shape[0],x:x+im.shape[1]]=im;cv2.putText(p,str(n),(14,52),cv2.FONT_HERSHEY_SIMPLEX,1.6,(0,0,0),4,cv2.LINE_AA);t.append(p)
  cols=4 if len(t)>2 else 2;rows=[np.hstack(t[i:i+cols]) for i in range(0,len(t),cols)];return np.vstack(rows)
B1=[(1,'sill1'),(2,'shelfL'),(3,'amph'),(4,'jug'),(5,'jar'),(6,'plate'),(7,'tray1'),(8,'tile')];B2=[(9,'lamp'),(10,'mag')]
EXTRA={1:'',2:'',3:''}
if __name__=='__main__':
  mode=sys.argv[1]
  if mode=='boards': cv2.imwrite(W+'board-1.jpg',board(B1),[1,92]);cv2.imwrite(W+'board-2.jpg',board(B2,760),[1,92]);print(len(prompt()),'chars');print(prompt()[:400])
  if mode=='call':
    take=int(sys.argv[2]);size=sys.argv[3] if len(sys.argv)>3 else '4K';import room as RM;RM.PRE=PRE7;RM.CAP=CAP7
    sys.path.insert(0,R+'scripts/render');import gemini_run as g
    src=cv2.imread(W+'whole-input.png');p=prompt(json.load(open(W+'whole-extra.json')).get(str(take),'') if os.path.exists(W+'whole-extra.json') else '')
    lid=f'{PRE7}mb1-{take}';model=g.CFG['models']['nano-banana-2']['id'];pr=g.CFG['prices_usd'][model];usd=round(pr['out'][size]+6000*pr['in_per_mtok']/1e6,4);os.makedirs(PD7,exist_ok=True)
    json.dump(dict(id=lid,model=model,size=size,aspect='16:9',input='the whole frame MB1, 2720 x 1530: relight/whole-input.png = mb1--v6d.png with the accepted right wall lamp of FB175-r2-lamp-1 and the halo taken off the wall at the left lamp',
      references=['relight/board-1.jpg: seller cut-outs numbered 1-8 on white','relight/board-2.jpg: seller cut-outs numbered 9-10 on white'],brief='assets/prompts/briefs/med-master.md (ROOM, LIGHT verbatim, PRODUCTS-MB1, NOT)',prompt=p,seed=None,
      approval='owner 2027-01-02 (FB177), cap $0.90'),open(f'{PD7}mb1-whole-{take}.json','w'),indent=1,ensure_ascii=False);open(f'{PD7}mb1-whole-{take}.txt','w').write(p+'\n')
    tot=RM.led(lid,cap=True,state='sending',model=model,cost_usd=usd,attempts=1,started=g.now(),stage='fb177-whole-brief',approval='owner 2027-01-02 FB177; cap 0.90',prompt_sha=hashlib.sha256(p.encode()).hexdigest()[:16],note=f'mediterranean master MB1 whole frame with the full brief, take {take}')
    try: out,_=g.call(model,dict(model=model,input=[jpg(src,95),jpg(cv2.imread(W+'board-1.jpg'),92),jpg(cv2.imread(W+'board-2.jpg'),92),dict(type='text',text=p)],response_modalities=['image'],response_format=dict(type='image',aspect_ratio='16:9',image_size=size)))
    except Exception as ex:
      mm=getattr(ex,'read',lambda:b'')();RM.led(lid,state='failed',cost_usd=0,note=g._redact(str(mm[:200])));print('ERR',type(ex).__name__,g._redact(str(ex)[:200]),g._redact(str(mm[:300])));raise SystemExit(1)
    if not out: RM.led(lid,state='failed',cost_usd=0,note='no image in the answer');raise SystemExit('no image')
    open(f'{W}whole-{take}.png','wb').write(out);RM.led(lid,state='generated',output=f'$HD_SCRATCH/collage71/paint-med/relight/whole-{take}.png',finished=g.now());print('ok',lid,usd,'total',tot)
