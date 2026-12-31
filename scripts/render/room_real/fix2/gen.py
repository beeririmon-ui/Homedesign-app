"""FB170d: one 4K sheet of four crops, products pasted roughly at computed place and size"""
from thr import *
import hashlib,base64,fcntl
sys.path[:0]=[R+'scripts/render',R+'scripts/render/room_whole'];import gemini_run as g,atlas
L=R+'status/render-ledger.json';CAP=1.5;PD=R+'assets/prompts/fb170d-2026-12-31/';SZ=(2752,1536)
def lset(lid,**kw):
  with open(S+'../fix1/ledger.lock','w') as k: fcntl.flock(k,fcntl.LOCK_EX);g.Ledger(L).set(lid,**kw)
def spent(): return sum(v.get('cost_usd',0) for k,v in g.Ledger(L).d['jobs'].items() if k.startswith('FB170d-'))
def call(name,imgs,prompt,size='4K',ar='16:9',note=''):
  model=g.CFG['models']['nano-banana-2']['id'];pr=g.CFG['prices_usd'][model];usd=round(pr['out'][size]+(1200*len(imgs)+800)*pr['in_per_mtok']/1e6,4);lid='FB170d-'+name
  if g.Ledger(L).d['jobs'].get(lid,{}).get('state') in('generated','sending'): return print('exists',lid)
  if spent()+usd>CAP: return print('HARD STOP',spent())
  parts=[]
  for i in imgs:
    im=cv2.imread(i);z=min(1,4096/max(im.shape));im=cv2.resize(im,None,fx=z,fy=z,interpolation=3) if z<1 else im;parts.append(dict(type='image',mime_type='image/jpeg',data=base64.b64encode(cv2.imencode('.jpg',im,[1,94])[1].tobytes()).decode()))
  os.makedirs(PD,exist_ok=True);json.dump(dict(id=lid,model=model,size=size,aspect=ar,seed=None,cost_usd=usd,inputs=[os.path.basename(i) for i in imgs],prompt=prompt,approval='FB169, FB170'),open(PD+name+'.json','w'),indent=1,ensure_ascii=False)
  row=dict(model=model,cost_usd=usd,attempts=1,stage='fb170',approval='FB169, FB170',prompt_sha=hashlib.sha256(prompt.encode()).hexdigest()[:16],note=note or name);lset(lid,state='sending',started=g.now(),**row)
  try:
    img,_=g.call(model,dict(model=model,input=parts+[dict(type='text',text=prompt)],response_modalities=['image'],response_format=dict(type='image',aspect_ratio=ar,image_size=size)))
    if not img: raise RuntimeError('no image')
  except Exception as e:
    m=getattr(e,'read',lambda:b'')();row['cost_usd']=0;lset(lid,state='failed',**{**row,'note':g._redact(str(m[:200]) or type(e).__name__)});return print('ERR',type(e).__name__,g._redact(str(m[:300])))
  open(S+name+'.png','wb').write(img);lset(lid,state='generated',**row,output='$HD_SCRATCH/fb170d/'+name+'.png',finished=g.now());print('ok',lid,cv2.imread(S+name+'.png').shape,usd,'total',round(spent(),3))
CR=dict(c0=('mb0',(1860,852,2220,1054)),pl=('mb1',(1820,990,2720,1494)),di=('mb1',(830,700,1130,868)),c1=('mb1',(1710,780,2070,982)))
def cutout(n):
  i=cv2.imread(C+f'cut-{n}.png',-1).astype(np.float32);a=i[...,3]/255;ys,xs=np.where(a>.3);r=(slice(ys.min(),ys.max()+1),slice(xs.min(),xs.max()+1));return i[...,:3][r],a[r]
def put(im,ca,cx,by,w,h,tone):
  c,a=ca;c=cv2.resize(c,(round(w),round(h)),interpolation=3);a=cv2.resize(a,(round(w),round(h)),interpolation=3)[...,None];x,y=round(cx-w/2),round(by-h);q=im[y:y+c.shape[0],x:x+c.shape[1]];q[:]=q*(1-a)+np.clip(c*np.float32(tone),0,255)*a;return im
def planter_cut():
  i=cv2.imread(C+'ref/plta-0.img').astype(np.float32);h=640;m=np.zeros((800,800),np.uint8)
  cv2.fillPoly(m,[np.int32([(52,232),(75,217),(100,209),(150,197),(200,192),(250,195),(300,207),(326,222),(329,240),(327,300),(316,380),(303,450),(285,520),(268,570),(255,590),(230,601),(190,607),(155,600),(130,570),(100,480),(80,400),(65,300)])],1)
  xs=np.arange(800);j=i.copy()
  for y in range(372,610): cx=190+ (y-240)*.012; k=np.clip((xs-(215-(y-372)*.12))/22,0,1)[:,None];j[y]=i[y]*(1-k)+i[y,np.clip((2*cx-xs).astype(int),0,799)]*np.float32([.84,.80,.78])*k
  for p,t in(([(52,234),(22,210),(14,195),(20,175),(35,160),(55,153),(75,162),(88,180),(95,205)],9),([(318,222),(340,227),(355,240),(385,258)],9),([(300,252),(340,247),(385,262)],10)): cv2.polylines(m,[np.int32(p)],False,1,t,cv2.LINE_AA)
  return j,np.float32(m)
def planter(im,f=1.,q=1.):
  c,a=planter_cut();gx=(xx-2538)/(.655*f*(1+.30*np.clip((yy-1130)/270,0,1)))+190.5+3*np.clip((yy-1130)/270,0,1);y0=1398-282*q;gy=np.where(yy<y0,271+(yy-y0)/(.52*f),271+(yy-y0)/(.83*q));w=cv2.remap(c,gx.astype(np.float32),gy.astype(np.float32),1);m=G(cv2.remap(a,gx.astype(np.float32),gy.astype(np.float32),1),.8)[...,None];return im*(1-m)+w*np.float32([.68,.72,.78])*m
def cells():
  k=cutout('cacl');hh,ww=k[1].shape;ft=np.zeros((hh,ww),np.float32);e=int(ww*.27);cv2.ellipse(ft,(ww//2,int(hh*.955)),(e,int(hh*.045)),0,0,360,1,-1);ft[int(hh*.4):int(hh*.955),ww//2-e:ww//2+e]=1;sh=(np.linspace(1.04,.80,ww)[None,:,None]*np.float32([163,184,194]));k=(k[0]*(1-ft[...,None])+sh*ft[...,None],np.maximum(k[1],ft));k[0][:int(hh*.42)]=cutout('cacl')[0][:int(hh*.42)];a=comp('mb0',off=('candle-holders',));[put(a,k,x,1003,54,41,(.66,.70,.75)) for x in(1999,2109)]
  b=comp('mb1',off=('candle-holders',));[put(b,k,x,y,49,37.5,(.66,.70,.75)) for x,y in((1843,911),(1944,919))]
  p=planter(comp('mb1',off=('planter','magazine-holder')))
  d=comp('mb1',off=('trinket-dish',));put(d,cutout('disuS'),986,830,36,12.5,(.72,.78,.84))
  return dict(c0=a,pl=p,di=d,c1=b)
def sheet(n,cl,ks):
  s=np.full((3072,5504,3),255,np.uint8)
  for i,k in enumerate(ks): b=CR[k][1];x,y,w,h=[int(q*2) for q in atlas.pos(i,2,2,SZ)];s[y:y+h,x:x+w]=cv2.resize(cl[k][b[1]:b[3],b[0]:b[2]].clip(0,255).astype(np.uint8),(w,h),interpolation=2)
  wr(n,s);return S+n
def board(items,n):
  T=[]
  for cap,p,b in items:
    i=cv2.imread(C+f'ref/{p}.img');h,w=i.shape[:2]
    if b: i=i[int(b[1]*h):int(b[3]*h),int(b[0]*w):int(b[2]*w)]
    z=min(640/i.shape[1],560/i.shape[0]);i=cv2.resize(i,None,fx=z,fy=z,interpolation=2);q=np.full((620,660,3),255,np.uint8);q[44:44+i.shape[0],10:10+i.shape[1]]=i;cv2.putText(q,cap,(10,32),0,.9,(0,0,0),2);T.append(q)
  wr(n,np.vstack([np.hstack(T[:3]),np.hstack(T[3:6])]));return S+n
P1="""Image 1 is a contact sheet of four separate photographs of the same sunlit bedroom, in a 2 x 2 grid with thin white gutters. Image 2 is a board with the seller's photos of the products, only to show what each product looks like. Return image 1 as exactly the same sheet: same grid, same gutters, in each photograph the same camera and framing, the same room, walls, furniture and light. Where products were cut out and roughly pasted in, photograph them again for real, standing in this room, at EXACTLY the same place, outline and size as the pasted ones, never larger, with the seller's shape, pattern, material and colour. They stand in the soft warm shade of the room, a little darker than in the seller's photos, no sun on them, the same grain and softness as the things beside them, with a dark thin contact line where they touch and a soft shadow on the surface to the right. No cut edges, no halo, nothing floating, nothing extra, no candles, no plants, no text.
Photograph 1 (top left): two low oatmeal stone candle holders L on the dark bedside table, seen almost from the side, empty: wide shallow round dish with a plain vertical rim on a short thick round foot; the round foot ends in a gentle curved ellipse on the wood, not in a flat line.
Photograph 2 (top right): one tall empty seagrass basket B on the wooden floor near the room corner. The camera is higher than its rim and looks down INTO it: the round opening is an open ellipse, one sees the inner back wall and a shaded inside, exactly as pasted. Body of thick twisted natural seagrass rope in even horizontal rows, tapering to a narrower round base, a rope loop handle at the left rim and one at the right rim. Inside: only shaded woven seagrass, no plastic.
Photograph 3 (bottom left): one small oval dark brown glazed stoneware dish D on the right end of the small wooden tray, next to the foot of the vase, standing flat on the tray on its low foot, exactly as small as pasted: thin rust-brown rim, a cream ring inside, dark brown centre. Vase and tray stay as they are.
Photograph 4 (bottom right): the same two stone candle holders L on the other side table seen a little from above, empty."""
B1=[('L stone candle holder 9.5 x 7.3 cm','cacl-6',(.2,.3,.8,.8)),('L pair, on wood','cacl-0',(0,.55,.95,.95)),('B seagrass basket 23 x 40 cm, seen from above','plta-0',(0,.2,.45,.8)),('B from the side','plta-1',(.2,.1,.95,1)),('D glazed dish 9.5 x 8.4 x 3 cm','disu-0',(.3,.1,.9,.8)),('D side','disu-5',None)]
CR['d0']=('mb0',(590,872,890,1040));CR['pm']=CR['pl']
def cells2():
  q=cells();e=comp('mb1',off=('planter','magazine-holder'));q['pl']=planter(e.copy(),.76,.92);q['pm']=planter(e.copy(),.66,.90)
  d=comp('mb0',off=('trinket-dish',));put(d,cutout('disuS'),748,988,49,17,(.66,.72,.78));q['d0']=d;return q
P2_=P1.split('Photograph 1 (top left)')[0]+"""The four photographs are DIFFERENT places; never copy one photograph into another.
Photograph 1 (top left): the top of a dark wooden bedside table with a rounded front corner, seen a little from above, a dark headboard at the far left. On it two low oatmeal stone candle holders L, empty: wide shallow round dish with a plain vertical rim on a short thick round foot, the foot standing on the wood with a gently curved lower edge. The right one stands a little lower in the picture than the left one.
Photograph 2 (top right) and photograph 3 (bottom left): one tall, SLENDER empty seagrass basket B on the wooden floor near the room corner: 23 cm wide and 40 cm high, clearly almost twice as high as wide. Keep it exactly as narrow as pasted, with free floor around it. The camera is higher than its rim and looks down into it: the round opening is an open ellipse, one sees the inner back wall and a shaded inside. Body of thick twisted natural seagrass rope in even horizontal rows, tapering to a narrower round base, a rope loop handle at the left rim and one at the right rim. Inside only shaded woven seagrass, no plastic.
Photograph 4 (bottom right): one small dark brown glazed stoneware dish D on the right part of the small wooden tray beside the foot of the vase, seen almost from the side, exactly as small as pasted, standing flat on its low foot: rust-brown rim, inside a narrow cream ring, dark brown centre, empty, no liquid. Vase and tray stay as they are."""
def main2(a):
  s=sheet('in-x2.png',cells2(),['c1','pl','pm','d0']);b=board(B1,'board-x1.jpg');wr('in-x1s.jpg',cv2.resize(cv2.imread(s),None,fx=.35,fy=.35,interpolation=3))
  if a!='pre': call('x2-'+a,[s,b],P2_,note='boho master wheels: tall basket at size, clay holders MB1, oval dish MB0')
if __name__=='__main__':
  if sys.argv[1]=='2': main2(sys.argv[2]);sys.exit()
  a=sys.argv[1];s=sheet('in-x1.png',cells(),['c0','pl','di','c1']);b=board(B1,'board-x1.jpg');wr('in-x1s.jpg',cv2.resize(cv2.imread(s),None,fx=.35,fy=.35,interpolation=3))
  if a!='pre': call('x1-'+a,[s,b],P1,note='boho master wheels: clay holders, tall basket, oval dish')
