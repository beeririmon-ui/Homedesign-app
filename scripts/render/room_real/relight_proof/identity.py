"""$0, code only (2027-01-02): identity back into the whole-frame take. Base = whole-frame take 1 registered to the frame, its magenta cast removed (low-frequency tone towards the input, +-10 %).
For each product that failed fidelity: the card-true outline of the collage (v5 mask); what the take's own object covers outside that outline is closed with the take's own wall (inpainted from the take, no plate);
inside the outline: fine and middle frequencies of luminance and the a*/b* of the seller cut, low frequencies of luminance (form shading, lit and shaded side, sun) of the take; then softened to the take's own grain
and wrapped at the edge with the take's wall. Lamps: the seller's strands and gaps, lit by the take's inner glow. Left table: tray and tile from the collage frame, toned by division with the take.
Writes mb1--v9.png, relight/identity.json, the sheet identity-back.jpg."""
from room import *
from r2 import seller,mblur
import fidelity_seg as fs,hashlib
a5=base5('mb1');M=masks('mb1');inp=cv2.imread(W+'whole-input.png').astype(np.float32);t=cv2.imread(W+'whole-1-reg.png').astype(np.float32)
base=(t*np.clip(cv2.GaussianBlur(inp,(0,0),60)/np.maximum(cv2.GaussianBlur(t,(0,0),60),1e-3),.9,1.1)).clip(0,255).astype(np.uint8);cv2.imwrite(W+'id-base.png',base)
J=json.load(open(W+'whole-1-judge.json'))['gate'];out=base.copy();rep={}
H,Wd=base.shape[:2];X=np.arange(Wd,dtype=np.float32)[None,:].repeat(H,0);Y=np.arange(H,dtype=np.float32)[:,None].repeat(Wd,1)
def nb(x,f,s): return cv2.GaussianBlur(x*f,(0,0),s)/np.maximum(cv2.GaussianBlur(f,(0,0),s),1e-3)
def grain(img,inner):
  g=cv2.cvtColor(img.clip(0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32);return 1.4826*float(np.median(np.abs((g-cv2.GaussianBlur(g,(0,0),1.0))[inner])))
def wall_without(img,region,m=None):
  "the take's own wall and surface closed over the take's object. Third run: the part of the take's object that lies OUTSIDE the true outline is closed with a 4 px margin (its soft edge left pale rims in runs 1-2); the rest with 2 px"
  reg=cv2.dilate(region.astype(np.uint8),np.ones((5,5),np.uint8))
  if m is not None: reg|=cv2.dilate((region&~m).astype(np.uint8),np.ones((9,9),np.uint8))
  return cv2.inpaint(img,reg*255,6,cv2.INPAINT_TELEA)
def finish(o,k,m,bg,wrap,target):
  mu=m.astype(np.uint8);inner=cv2.erode(mu,np.ones((7,7),np.uint8))>0;sg=0.0;g0=grain(o,inner)
  if g0>target:
    for s in np.arange(.3,2.01,.1):
      b=cv2.GaussianBlur(o,(0,0),float(s))
      if grain(b,inner)<=target: break
    sg=float(s);o=b
  A=np.clip((cv2.GaussianBlur(mu.astype(np.float32),(0,0),wrap)-.5)*2,0,1)[...,None];res=o*A+bg*(1-A);return res,sg,g0
def settle(res,m):
  global out
  o=out.astype(np.float32);o[m]=res[m];mu=m.astype(np.uint8);band=(cv2.dilate(mu,np.ones((5,5),np.uint8))>0)&~(cv2.erode(mu,np.ones((5,5),np.uint8))>0);o[band]=cv2.GaussianBlur(o,(0,0),.7)[band];out=o.clip(0,255).astype(np.uint8)
# ---- left table: tray and tile lie as in the collage frame; its pixels, toned by division with the take ----
R_=np.zeros((H,Wd),np.float32);R_[812:856,902:1034]=1;R_[782:856,976:1034]=1;R_=cv2.GaussianBlur(R_,(0,0),4)       # tray, tile, and where the take stood a tile up behind them
free=(cv2.dilate((R_>.02).astype(np.uint8),np.ones((41,41),np.uint8))>0)&~(R_>.02)&~cv2.dilate(M['nvase'].astype(np.uint8),np.ones((9,9),np.uint8)).astype(bool);f=free.astype(np.float32)[...,None]
tone=np.clip(cv2.GaussianBlur(base*f,(0,0),25)/np.maximum(cv2.GaussianBlur(inp*f,(0,0),25),1e-3),.75,1.3);o=out.astype(np.float32);o=o*(1-R_[...,None])+(inp*tone)*R_[...,None];out=o.clip(0,255).astype(np.uint8)
rep['tray_tile']=dict(method='collage-frame pixels (v6d state = FB173 painting) toned by the ratio take/collage round the region',tone_min=round(float(tone[R_>.5].min()),3),tone_max=round(float(tone[R_>.5].max()),3))
# ---- ceramics ----
for k,wrap in (('shelfL',1.5),('jar',1.2),('sill',1.6),('nvase',1.2)):
  m=M[k];T=fs.seg(base,k,M);bg=wall_without(out,T|m,m).astype(np.float32);ex9=cv2.dilate((T&~m).astype(np.uint8),np.ones((9,9),np.uint8))>0;S,A=seller(k,a5,M,CUT[k]);ok=(A&m).astype(np.float32);S=np.where(A[...,None],S,mblur(S,ok,4))
  if k!='shelfL': S=inp.copy()        # sill, left-table vase, jar: the seller cut does not register on them (another view of the piece; ECC 0.69 and worse, the first run came out torn). Their texture is the collage frame's own object, in the true outline
  ys,xs=np.nonzero(m);w=xs.max()-xs.min()+1;s=max(.18*w,6.)
  Ls=lab(S);Lt=lab(base);core=(T&m).astype(np.float32);core=cv2.erode(core,np.ones((5,5),np.uint8));mf=cv2.erode(m.astype(np.uint8),np.ones((3,3),np.uint8)).astype(np.float32)
  low_t=nb(Lt[...,0],core,s);low_s=nb(Ls[...,0],mf,s);ratio=np.clip(Ls[...,0]/np.maximum(low_s,1),.5,1.6);N=Ls.copy();N[...,0]=np.clip(low_t*ratio,0,100)
  for c in (1,2): N[...,c]=Ls[...,c]+.25*(nb(Lt[...,c],core,s)-nb(Ls[...,c],mf,s))
  o=cv2.cvtColor(N,cv2.COLOR_LAB2BGR)*255;cur_=out.astype(np.float32);extra=ex9&~m;cur_[extra]=bg[extra];out=cur_.clip(0,255).astype(np.uint8)            # the take's object outside the true outline: the take's own wall
  res,sg,g0=finish(o,k,m,bg,wrap,J[k]['grain']);settle(res,m);rep[k]=dict(outline='v5 mask (collage, card size)',take_outside_px=int(extra.sum()),true_outside_take_px=int((m&~T).sum()),lowpass_sigma=round(s,1),soften_sigma=round(sg,2),grain_before=round(g0,2),grain_target_take=J[k]['grain'],wrap=wrap)
# ---- wall lamps ----
for k,bulb in (('lampR',(1880.,505.)),('lampL',(992.,548.))):
  m=M[k];T=fs.seg(base,k,M);bg=wall_without(out,T|m,m).astype(np.float32);ex9=cv2.dilate((T&~m).astype(np.uint8),np.ones((9,9),np.uint8))>0;S=a5.astype(np.float32)       # in v5 the lamp IS the seller cut in place (detail correlation 0.91)
  ys,xs=np.nonzero(m);x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max();w=x1-x0+1;ysh=y0+(y1-y0)*.47;shade=m&(Y>ysh);arm=m&~shade;Ls=lab(S);Lt=lab(base);core=cv2.erode((T&m).astype(np.uint8),np.ones((3,3),np.uint8)).astype(np.float32)
  # arm, rings, plate: seller texture, the take's shading
  s=max(.2*w,6.);af=arm.astype(np.float32);low_t=nb(Lt[...,0],core*af,s);low_s=nb(Ls[...,0],af,s);N=Ls.copy();N[...,0]=np.where(arm,np.clip(low_t*np.clip(Ls[...,0]/np.maximum(low_s,1),.4,1.7),0,100),N[...,0])
  # shade: strands and gaps of the seller; the gaps show the take's glow, the strands are the seller's rope lit by it from behind
  sf=shade.astype(np.float32);glowL=nb(Lt[...,0],core*sf,5.);glowA=nb(Lt[...,1],core*sf,5.);glowB=nb(Lt[...,2],core*sf,5.);hp=Ls[...,0]-nb(Ls[...,0],sf,4.);strand=np.clip((hp+2)/6,0,1)              # the rope is lighter than the gaps in the studio cut
  r=np.hypot(X-bulb[0],Y-bulb[1])/(.5*w);near=np.exp(-(r/.7)**2)
  hot=nb(Lt[...,0],core*sf,1.6);Lgap=np.clip(np.maximum(hot,glowL)*(1.04+.10*near),0,99);Lstr=np.clip(glowL*(.80-.06*near)*np.clip(Ls[...,0]/np.maximum(nb(Ls[...,0],strand*sf,4.),1),.6,1.5),0,100)
  N[...,0]=np.where(shade,Lstr*strand+Lgap*(1-strand),N[...,0]);N[...,1]=np.where(shade,(.4*Ls[...,1]+.6*glowA)*strand+glowA*(1-strand),N[...,1]);N[...,2]=np.where(shade,(.4*Ls[...,2]+.6*glowB)*strand+(glowB+3*near)*(1-strand),N[...,2])
  o=cv2.cvtColor(N,cv2.COLOR_LAB2BGR)*255;cur_=out.astype(np.float32);extra=ex9&~m;cur_[extra]=bg[extra];out=cur_.clip(0,255).astype(np.uint8)
  res,sg,g0=finish(o,k,m,bg,1.0,max(J[k]['grain'],9.0));settle(res,m);rep[k]=dict(outline='v5 mask (the seller cut in place)',take_outside_px=int(extra.sum()),soften_sigma=round(sg,2),grain_before=round(g0,2),grain_target_take=J[k]['grain'])
cv2.imwrite(O+'mb1--v9.png',out);rep['sha256']=hashlib.sha256(open(O+'mb1--v9.png','rb').read()).hexdigest()
# ---- gates and measures ----
h=cv2.imread(F148+'defaults-MB1--v3.webp');G={}
for k in ('sill','shelfL','shelfR','nvase','pitcher','jar','lampL','lampR'):
  G[k]={}
  for n,img in (('take',base),('v9',out)):
    g=gate1(k,img,'mb1',M,lit=k.startswith('lamp'));r=measure(img,M[k],np.any([M[j] for j in M if j!=k],0));g.update(edge_px=r['edge_px'],grain=r['grain_obj'],dL_window_far=r['dL_window_minus_far']);g.pop('against');G[k][n]=g
  print(k,'take',[G[k]['take'][x] for x in ('dE76','dL','outline_iou','pattern_corr','width_ratio','height_ratio','edge_px','grain','dL_window_far')],G[k]['take']['fails']);print(k,'v9  ',[G[k]['v9'][x] for x in ('dE76','dL','outline_iou','pattern_corr','width_ratio','height_ratio','edge_px','grain','dL_window_far')],G[k]['v9']['fails'])
allm=np.zeros((H,Wd),np.uint8)
for k in ('sill','shelfL','nvase','jar','lampL','lampR'): allm|=M[k].astype(np.uint8)|fs.seg(base,k,M).astype(np.uint8)
far=(cv2.dilate(allm,np.ones((25,25),np.uint8))==0)&(R_<.01);rep['changed_px_beyond_12px_of_the_objects_and_the_tray_region']=int(((out!=base).any(2)&far).sum());rep['gate']=G;json.dump(rep,open(W+'identity.json','w'),indent=1);print({k:v for k,v in rep.items() if k!='gate'})
# ---- sheet: columns 1 hero, 2 whole take, 3 identity restored; rows at x1: ledge + right lamp, right table, left table + sill, left lamp; last row x2 ----
V=[h,base,out];g=14
def lab_(im,n):
  bar=np.full((50,im.shape[1],3),255,np.uint8);cv2.putText(bar,str(n),(8,40),cv2.FONT_HERSHEY_SIMPLEX,1.3,(0,0,0),3,cv2.LINE_AA);return np.vstack([bar,im])
def row(cells):
  Hh=max(c.shape[0] for c in cells);r=[]
  for c in cells:
    p=np.full((Hh,c.shape[1],3),255,np.uint8);p[:c.shape[0]]=c;r+=[p,np.full((Hh,g,3),255,np.uint8)]
  return np.hstack(r[:-1])
Q=[[1150,320,2050,660],[1700,720,2080,960],[560,600,1080,900],[880,420,1130,620]];R3=[row([lab_(v[q[1]:q[3],q[0]:q[2]],i+1) for i,v in enumerate(V)]) for q in Q]
def hs(L):
  Hh=max(c.shape[0] for c in L);return np.hstack([np.vstack([c,np.full((Hh-c.shape[0],c.shape[1],3),255,np.uint8)]) for c in L])
x2=lambda v,q: cv2.resize(v[q[1]:q[3],q[0]:q[2]],None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
R3.append(row([lab_(hs([x2(v,[1240,470,1370,640]),x2(v,[1780,380,1970,570]),x2(v,[1850,810,1970,930]),x2(v,[600,640,740,780]),x2(v,[895,720,1040,860])]),i+1) for i,v in enumerate(V[1:],start=2)]))
Wm=max(r.shape[1] for r in R3);rows=[]
for r in R3:
  p=np.full((r.shape[0]+g,Wm,3),255,np.uint8);p[:r.shape[0],:r.shape[1]]=r;rows.append(p)
s=np.vstack(rows);cv2.imwrite(PM+'identity-back.jpg',s,[1,90]);print(s.shape)
cv2.imwrite(W+'t_id.jpg',np.vstack([hs([x2(v,[1240,470,1370,640]),x2(v,[1780,380,1970,570]),x2(v,[1850,810,1970,930]),x2(v,[600,640,740,780]),x2(v,[895,720,1040,860]),x2(v,[930,450,1060,590])]) for v in (base,out)]),[1,88])
cv2.imwrite(W+'t_id1.jpg',np.vstack([v[300:1000,540:2100] for v in (base,out)]),[1,85])
