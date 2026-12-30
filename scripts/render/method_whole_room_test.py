import sys,os,base64,hashlib
R='/home/user/homedesign-app/';sys.path.insert(0,R+'scripts/render')
import gemini_run as g,cv2
S='/tmp/claude-0/s/413234451779/scratchpad/'
P=("Image 1 is a photomontage of a bohemian bedroom: every object was pasted in separately, so the objects do not share the room's light. Image 2 is the same room, same camera, photographed empty: it shows the true light. "
"Produce ONE real photograph of the furnished room, as if everything had really stood there when the picture was taken. "
"Keep exactly the camera, framing, architecture, wall colours and the wooden furniture of image 2. Keep every object of image 1: the same products, shapes, colours, patterns, materials, sizes and positions; add nothing and remove nothing. "
"Relight the objects with the real light of image 2: low warm sunlight enters from the window on the left and throws window-shaped patches of sun with soft shadow bars across the terracotta niche, the headboard, the pillows, the green waffle blanket and the bedding, bending over the folds of the cloth. "
"Each object stands truly on its surface, seen in the same perspective as that surface, with a tight dark contact line and a soft shadow that falls to the right, away from the window. The vase on the window sill stands flat on the sill in front of the open casement and is lit from behind. The wall lamps are fixed flat to the wall and throw a soft weak glow and a shadow on the plaster. The round straw plate hangs flat on the back wall of the niche. The candlesticks and the tray rest on the bedside tables. The basket and the magazine rack stand on the dark floor boards and pick up their colour. "
"Fabrics sink into each other with natural weight. No cut-out edges, no halos, no floating objects. Photographic, natural contrast, full tonal range.")
P2=P+(" INVENTORY, every item must be visible exactly as in image 1: (1) the brown reed roller blind covering the upper third of the window, although image 2 has none; (2) the angular faceted cream vase with a pinched, slanted mouth and wide shoulders on the window sill, its exact outline from image 1; (3) the plain tall cylindrical cream vase standing on the wooden tray on the LEFT bedside table; (4) the small dish beside it; (5) two wall lamps; (6) the round straw wall plate; (7) two rust-red pillows; (8) the small olive cushion; (9) the bedding with tufted stripes; (10) the green waffle blanket with fringe; (11) two brass candlesticks WITHOUT candles; (12) the rattan floor lamp; (13) the seagrass basket; (14) the macrame magazine rack. "
"The sun patches are gentle, about one stop brighter than the shade: the blanket stays clearly GREEN and its weave stays visible inside them, nothing is burnt out.")
def go(mk,n=1):
    P=P2 if n>1 else globals()['P']
    model=g.CFG['models'][mk]['id'];pr=g.CFG['prices_usd'][model];usd=round(pr['out']['2K']+4000*pr['in_per_mtok']/1e6,4);lid=f'METHOD-boho-MB0-{mk}-t{n}'
    L=R+'status/render-ledger.json'
    if g.Ledger(L).d['jobs'].get(lid): return print('exists',lid)
    parts=[]
    for f in('diag/mb0-comp.png','PLATE'):
        im=cv2.imread(S+f if f!='PLATE' else R+'assets/renders/fb119-rooms-2026-12-18/master/plate-boho-master-MB0.jpg');im=cv2.resize(im,(2720,1530));b=cv2.imencode('.jpg',im,[1,94])[1].tobytes()
        parts.append(dict(type='image',mime_type='image/jpeg',data=base64.b64encode(b).decode()))
    g.Ledger(L).set(lid,state='sending',model=model,cost_usd=usd,attempts=1,started=g.now(),stage='method-test',approval='FB153',prompt_sha=hashlib.sha256(P.encode()).hexdigest()[:16],note='method test: whole-room harmonised hero')
    try: img,_=g.call(model,dict(model=model,input=parts+[dict(type='text',text=P)],response_modalities=['image'],response_format=dict(type='image',aspect_ratio='16:9',image_size='2K')))
    except Exception as e:
        m=getattr(e,'read',lambda:b'')(); g.Ledger(L).set(lid,state='failed',cost_usd=0,note=g._redact(str(m[:200])));return print('ERR',type(e).__name__,g._redact(str(m[:300])))
    open(S+f'method/{mk}-t{n}.png','wb').write(img);g.Ledger(L).set(lid,state='generated',output=f'$HD_SCRATCH/method/{mk}-t{n}.png',finished=g.now());print('ok',lid,usd)
go(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 1)
