def big(P,m):
    n,lb,st,c=cv2.connectedComponentsWithStats(m.astype(np.uint8)); return P,lb==1+int(np.argmax(st[1:,4]))
for n_,L_ in dict(apricot=(81.,9.,18.5),pink=(76.,11.5,6.5),ivory=(91.,-.3,6.),red=(37.,35.,21.)).items():
    F['lumbar-'+n_]=lambda n_=n_,L_=L_: one('lumbar-'+n_,raw('lumbar-linen'),g=True,vs=.8,lab_=L_)
F['x-orange-hopsack']=lambda: one('x-orange-hopsack',X('still-f150-orange-hopsack'),flip=True,vs=.78)
F['hyacinth-box']=lambda: one('hyacinth-box',raw('hyacinth-box'),vs=.83,lab_=(64.,8.,26.))
def crate(P,m):   # the hand holes and the gaps are open: backdrop seen through them is no wood
    L=cv2.GaussianBlur(Lb(P).astype(np.float32),(0,0),1); h=(L[...,0]>80)&(np.abs(L[...,2]-7)<14)&m; h=cv2.morphologyEx(h.astype(np.uint8),cv2.MORPH_OPEN,E3(5)); return P,m&(cv2.dilate(h,E3(5))==0)
F['wood-crate']=lambda: one('wood-crate',raw('wood-crate'),flip=True,vs=.86,lab_=(61.,9.,23.),op=crate)
F['x-wood-pegs']=lambda: one('x-wood-pegs',X('R-nordic-hall-studio-still-wall-hooks-1'),wall=True)
F['x-globe-disc']=lambda: one('x-globe-disc',X('still-f150-globe-disc'),flip=True,wall=True)
F['x-hemp-tiers']=lambda: one('x-hemp-tiers',X('still-f150-hemp-tiers'),flip=True,wall=True,hs=1.24,lab_=(72.,3.,15.6))
F['x-tulip']=lambda: one('x-tulip',X('still-f150-tulip-swan'),flip=True,wall=True,hs=1.25,pair=(.14,.12),fill=.76)
F['goose-opal-pair']=lambda: one('goose-opal-pair',raw('goose-opal-2'),flip=True,wall=True,thr=.06,vm=(0,0,.495,.495,.715,.772),pair=(.12,.1),fill=.76)
F['x-beam-ball']=lambda: one('x-beam-ball',X('still-f150-beam-ball'),flip=True,wall=True)
F['bow-shade-2']=lambda: one('bow-shade-2',raw('bow-shade-2'),flip=True,wall=True)
F['x-clay-pillars']=lambda: one('x-clay-pillars',X('still-f150-clay-pillars'),op=big,fill=.6)
F['pine-pegs']=lambda: one('pine-pegs',raw('pine-pegs'),wall=True,lab_=(69.,6.,34.))
def ledge():
    P,m=load(X('still-f150-dowel-ledge'),.5,True); P=inner(P,m); P=recol(P,m,hx((83.,1.5,19.)),.3,1.); h=np.ptp(np.nonzero(m)[0]); return lay('x-dowel-ledge-pair',[(P,m,0,0),(P,m,0,h*1.22)],True,1.)
F['x-dowel-ledge-pair']=ledge
F['black-ribbed-24']=lambda: one('black-ribbed-24',raw('black-ribbed-24'),hs=.79)
F['light-wood-bowl']=lambda: one('light-wood-bowl',raw('light-wood-bowl'),vs=.8,lab_=(60.,15.5,36.))
F['rust-cone-bowl']=lambda: one('rust-cone-bowl',raw('rust-cone-bowl'),vs=.85)
def trav():   # the left side of the stone was cut ragged: the straight side is drawn again and the missing sliver filled with the stone just beside it
    P,m=load(X('R-nordic-bath-studio-still-soap-dispenser-3')); P=cv2.resize(P.astype(np.float32),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC).astype(np.float64); W=1024; m=cv2.GaussianBlur(cv2.resize(m.astype(np.float32),(W,W)),(0,0),1.5)>.5
    z=lambda x,y:(2*(120+x/5.4),2*(150+y/5.4)); y=np.arange(W); y0,y1=z(0,170)[1],z(0,1440)[1]; t=(y-y0)/(y1-y0); Lx=z(70,0)[0]+t*(z(92,0)[0]-z(70,0)[0]); Rx=z(786,0)[0]+t*(z(768,0)[0]-z(786,0)[0]); n=m.copy()
    for q in range(int(y0),W):
        if not m[q].any(): continue
        l,r=np.nonzero(m[q])[0][[0,-1]]
        a,b=(int(round(Lx[q])),int(round(Rx[q]))) if q<y1 else (None,None)
        if a is None:   # the round foot
            c=(Lx[int(y1)]+Rx[int(y1)])/2; h=r-c; a,b=int(round(c-h)),r
        n[q]=False; n[q,a:b+1]=True; s_=max(l,a)+9; e_=min(r,b)-5; k=np.arange(a-14,s_); P[q,k]=P[q,2*s_-k]; k=np.arange(e_+1,b+14); P[q,k]=P[q,2*e_-k]
    up=~(np.arange(W)>=y0)[:,None]; P=np.where(up[...,None],inner(P,n,5),P); P=cv2.GaussianBlur(P,(0,0),.01) if 0 else P
    n=cv2.GaussianBlur(n.astype(np.float32),(0,0),1.5)>.5; ys=np.nonzero(n)[0]; c=lambda Y:(z(0,Y)[1]-ys.min())/np.ptp(ys); rw=[0,1,c(70),1,c(130),1.18,1,1.18]
    P=rowwarp(P,n,rw).astype(np.float64); n=rowwarp(n.astype(np.float32),n,rw)>.5; return lay('x-travertine-d',[(P,n,0,0)],False,1.4)
F['x-travertine-d']=trav
def bunny(P,m):
    H,W=m.shape; y=np.arange(H)[:,None]/H; L=cv2.GaussianBlur(Lb(P).astype(np.float32),(0,0),1); a,b=L[...,1],L[...,2]; O=Lb(P).astype(np.float64)
    ear=np.clip((a-3)/3,0,1)*(b<22)*(y<.325); col=np.clip((b-24)/10,0,1)*(y>.45)*(y<.57)
    dot=(y>.52)|((y>.38)&(y<.43)&(a>12)); wht=np.clip((86-0-L[...,0])*-.2,0,1)*(1-ear)*(1-col)*(np.abs(a-1)<4)
    N=O.copy(); N[...,1]=O[...,1]*(1-ear)+3.2*ear; N[...,2]=O[...,2]*(1-ear)+10.5*ear
    N[...,1]=N[...,1]*(1-col)+(O[...,1]*.4+7.5)*col; N[...,2]=N[...,2]*(1-col)+(O[...,2]*.52+1)*col; N[...,0]+=-1*col+2*ear
    N[...,1]+=1.6*wht; N[...,2]+=3.2*wht; N[...,0]-=1.2*wht; return un(N),m
F['toy-bunny']=lambda: one('toy-bunny',raw('toy-bunny'),op=bunny,thr=.12)
def oval():
    P,m=load(X('R-nordic-hall-studio-still-ceiling-lights-1')); P=cv2.resize(P.astype(np.float32),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC).astype(np.float64); W=1024; m=cv2.GaussianBlur(cv2.resize(m.astype(np.float32),(W,W)),(0,0),3)>.5
    y=np.arange(W); yc=int(.515*W); l=np.array([np.nonzero(m[q])[0].min() if m[q].any() else W for q in y]); r=np.array([np.nonzero(m[q])[0].max() if m[q].any() else 0 for q in y]); ax=(l[int(.47*W):int(.52*W)].min()+int(.572*W))/2
    hw=np.where(y<yc,ax-l,r-ax).astype(float); jt=slice(int(.50*W),int(.575*W)); q=np.r_[np.arange(int(.42*W),int(.50*W)),np.arange(int(.585*W),int(.635*W))]; c=np.polyfit(q,hw[q],4); hw[jt]=np.polyval(c,y[jt]); hw=cv2.GaussianBlur(hw[:,None].astype(np.float32),(1,0),1,sigmaY=5)[:,0]
    XX=np.arange(W)[None]; n=(np.abs(XX-ax)<=hw[:,None])&(y[:,None]>.36*W)&(y[:,None]<.648*W)&(hw[:,None]>4)
    mx=np.clip(np.round(2*ax-XX).astype(int),0,W-1).repeat(W,0); Y=y[:,None].repeat(W,1); mir=P[Y,mx]; low=np.clip((y[:,None]-.50*W)/(.04*W),0,1)*(XX<ax); up=np.clip((.56*W-y[:,None])/(.03*W),0,1)*np.clip((XX-ax-.10*W)/(.05*W),0,1)
    A=P*(1-low[...,None])+mir*low[...,None]; A=A*(1-up[...,None])+mir*up[...,None]; A=inner(A,n,7); w=np.ptp(np.nonzero(n)[1]); return lay('x-ovals-pair',[(A,n,w*.56,-w*.15),(A,n,0,0)],False,1.4)
F['x-ovals-pair']=oval
PA_=lambda P,A,j:P[j-12:j+12][cv2.erode(A.astype(np.uint8),E3(7))[j-12:j+12]>0].mean(0)
def branch():
    P,m=load(X('still-f150-branch-ball'),.1); W=1024; yy_=np.arange(W)[:,None]; m&=~((yy_>330)&(np.arange(W)[None]<458)&~(np.arange(W)[None]>435)); ap=np.zeros(m.shape,np.uint8); cv2.fillPoly(ap,[np.array([412,326,403,353,391,380,379,420,371,460,366,490,362,530,361,580,361,700,363,718,366,721,398,721,403,714,403,580,404,530,410,480,422,420,434,380,455,328]).reshape(-1,2)],1); m|=ap>0; m[300:,:435]&=(cv2.erode(cv2.dilate(ap,E3(5)),E3(5))[300:,:435]>0)|(yy_[300:]<330)&(Lb(P)[300:,:435,2]>21); m[330:,435:458]&=(ap[330:,435:458]>0)|(yy_[330:]>420); m[722:]=False; P=inner(P,m,3); yy,xx=np.mgrid[0:W,0:W]/W; B=m&(((xx>.47)&(yy>.30))|((xx>.418)&(yy>.42))); A=m&~B
    c=int(.14*W); j=int(.47*W); cx=lambda y:np.nonzero(A[y])[0].mean(); w=lambda y:np.ptp(np.nonzero(A[y])[0]); P2=P.copy(); A2=A.copy(); A2[j:]=False
    P=near(P,A) if False else P
    PA=near(P,cv2.erode(A.astype(np.uint8),E3(5))>0); s0,s1=cx(j)-cx(j+c),0.; q0,q1=PA_(P,A,j),PA_(P,A,j+c)
    e_=int(np.nonzero(A.any(1))[0].max()); A2[e_-c+1:]=False
    for y in range(j-60,e_-c):
        t=np.clip((y-(j-60))/60,0,1); d=int(round(cx(min(j,y))-cx(min(y+c,e_)) if y<=j else s0)); sr=np.roll(PA[y+c],d,0)*(1+(q0/q1-1)*np.clip(1-(y-j)/110,0,1)); sm=np.roll(A[y+c],d); P2[y]=np.where(A[y][:,None]|sm[:,None],PA[y]*(1-t)+sr*t,P2[y]) if y<j else np.where((xx[y]<.418)[:,None],sr,P2[y])
        A2[y]=(A[y] if t<.5 else sm)
    G=np.pad(A2,((0,0),(0,0))).astype(np.float32); G=cv2.GaussianBlur(G,(0,0),4)>.5; band=(yy>.40)&(yy<.52); P2=np.where((band&~B)[...,None],near(P2,cv2.erode(A2.astype(np.uint8),E3(7))>0),P2); A2=np.where(band,G,A2); n=A2|B; P2=np.where(B[...,None],P,P2); return lay('x-branch-ball',[(P2[:,::-1],n[:,::-1],0,0)],True,1.)
F['x-branch-ball']=branch
def pad(P,m):
    O=Lb(P).astype(np.float64); w=np.clip((O[...,1]-8)/8,0,1); O[...,1]-=5.5*w; O[...,2]+=2.*w; O[...,0]+=6*w; return un(O),m
F['paddles']=lambda: one('paddles',raw('paddles'),op=pad,hs=1.18,sh=1.3)
def jute():
    P,m=load(raw('jute-box'),.5,True); a_=Lb(P); h_=cv2.morphologyEx(((a_[...,0]>84)&(a_[...,2]<14)&m&(np.arange(1024)[:,None]<.32*1024)).astype(np.uint8),cv2.MORPH_OPEN,E3(5)); m&=cv2.dilate(h_,E3(5))==0; P=inner(P,m); O=cv2.GaussianBlur(Lb(P).astype(np.float32),(0,0),1.5); lea=np.clip(np.maximum((50-O[...,0])/8,(O[...,1]-7)/4),0,1); lea=cv2.GaussianBlur(lea,(0,0),1)[...,None]
    Q=recol(P,m,hx((75.,1.8,12.)),1.,1.); return lay('jute-box',[(Q*(1-lea)+P*lea,m,0,0)],False,1.3)
F['jute-box']=jute
def half():
    P,m=load(raw('halfshade-lightgray'),.5,True,True); P=inner(P,m); W=1024; O=cv2.GaussianBlur(Lb(P).astype(np.float32),(0,0),1.6)
    pg=poly(m,[1-.06,.415,1-.18,.35,1-.345,.42,1-.70,.55,1-.62,.67,1-.40,.60,1-.06,.47],3); s=((O[...,2]<2.2)&(O[...,0]>np.median(O[...,0][m])+6)&m&(pg>.5)).astype(np.uint8); s=cv2.morphologyEx(cv2.morphologyEx(s,cv2.MORPH_OPEN,E3(5)),cv2.MORPH_CLOSE,E3(15)); s=cv2.dilate(s,E3(5)); half.s=s; w=cv2.GaussianBlur(s.astype(np.float32),(0,0),1.2)[...,None]
    cl=m&(s==0); med=np.median(P[cl&(O[...,0]>np.percentile(O[...,0][cl],40))],0); bl=lambda A,k:cv2.GaussianBlur(A.astype(np.float32),(0,0),k); sm=np.median(P[(s>0)],0)
    d=(-int(.0875*W),-int(.0625*W)); T=np.float32([[1,0,-d[0]*1.05],[0,1,-d[1]*1.05]]); tx=P/bl(P,10); tx=cv2.warpAffine(tx.astype(np.float32),T,(W,W),borderMode=cv2.BORDER_REFLECT); tx2=cv2.warpAffine((P/bl(P,10)).astype(np.float32),np.float32([[1,0,-d[0]*2],[0,1,-d[1]*2]]),(W,W),borderMode=cv2.BORDER_REFLECT)
    r_=(m&(pg>.5)&(s==0)&(O[...,2]<2.6)&(O[...,0]>np.median(O[...,0][cl])+3)); r_=cv2.GaussianBlur(cv2.dilate(r_.astype(np.uint8),E3(3)).astype(np.float32),(0,0),1)[...,None]; P=P*(1-r_)+np.clip(P/sm,.3,1.1)*med*r_; N=np.clip(P/sm,.3,1.15)*med*tx; P=P*(1-w)+N*w; P=recol(P,m,hx((77.5,-1.2,4.5)),1.,1.); return lay('halfshade-lightgray',[(P,m,0,0)],False,1.3)
F['halfshade-lightgray']=half

# lightness or hue against the SKU photo: the old post again with the measured colour, full strength
H_=lambda i,L_,**k: F.__setitem__(i,lambda: (recipes.R[i][1].update(hex=hx(L_),Lg=1.,**k),recipes.do(i)))
H_('rope-lightgrey',(59.,.3,-.8)); H_('green-waffle-shower',(51.,-7.,10.4)); H_('duvet-silvergray',(77.,.1,1.6)); H_('duvet-milktea',(74.,2.9,19.5)); H_('x-halfshade-beige',(76.,-.5,7.))
H_('chip-baskets',(63.,14.5,40.)); H_('round-pump-greige',(69.5,1.1,15.6)); H_('rimmed-plate',(87.,1.7,6.)); H_('rattan-cup',(61.,14.,29.)); H_('chenille-flange',(48.5,-7.,18.)); H_('hemp-throw',(79.,-8.8,8.5)); H_('brown-waffle-shower',(19.,7.3,7.8)); H_('x-pad-ricegray',(88.5,0.,5.5)); H_('walnut-tray-25',(36.,18.,23.))
import sdf3d
def body(i,f,**k):
    m,c=f(); P=np.ones(m.shape+(3,)); P[m]=c; return inner(P,m,3),m
def rod(P,m,w=.012):   # the black stem and cord up to the top of the picture
    return P,m
F['ring-chamberstick']=lambda: (lambda P,m: lay('ring-chamberstick',[(recol(P,m,hx((88.,1.9,8.2)),1.,1.),m,0,0)],False,1.5))(*body(0,sdf3d.stick))
def pump():
    P,m=body(0,sdf3d.pumpkin); P=P/FIELD*np.array([1.12,1.08,1.10]); P=np.minimum(P,.96/FIELD.min()*np.array([.86,.86,.86])); i='x-pumpkin'; lay(i,[(P,m,0,0)],True,0.); o=np.load(S+f'out/{i}.npy').astype(np.float64); mo=cv2.imread(S+f'out/{i}-mask.png',0)>127; y0=np.nonzero(mo[:,500:524].any(1))[0].min()
    X=np.arange(1024); 
    for hw,a,b in((3.2,0,y0-70),(5.,y0-70,y0+3),(8.,y0-74,y0-58),(17.,y0-7,y0+4)):
        c=np.clip(hw+.5-np.abs(X-511.5),0,1); t=np.clip((X-511.5)/hw,-1,1); col=(.018+.05*np.exp(-((t+.35)/.25)**2))[:,None]*np.ones(3)/FIELD; o[max(a,0):b]=o[max(a,0):b]*(1-c[:,None])+col*c[:,None]; mo[max(a,0):b]|=c>.5
    np.save(S+f'out/{i}.npy',o.astype(np.float16)); save(o,S+f'out/{i}.png'); cv2.imwrite(S+f'out/{i}-mask.png',mo.astype(np.uint8)*255); return check(i,o,mo,1)
F['x-pumpkin']=pump
def planter():
    P,m=load(raw('planter-red-2')); W=1024; X=np.arange(W)[None]/W; Y=np.arange(W)[:,None]/W; u=np.clip(1-((X-.500)/.235)**2,0,1); yb=np.where(np.abs(X-.5)<.235,.752+.052*np.sqrt(u),.752+(np.abs(X-.5)-.235)*-.2); n=m&(Y<yb); P=near(P,cv2.erode(n.astype(np.uint8),E3(9))>0); n=cv2.GaussianBlur(n.astype(np.float32),(0,0),9)>.5
    e=np.clip((yb-Y)/.05,0,1); P=P*(1-.38*(1-e)**2*(Y>.70))[...,None]; return lay('planter-red-2',[(P,n,0,0)],False,1.5)
F['planter-red-2']=planter
def pleat():
    P,m=load(X('still-f150-pleat-walnut'),.12); W=1024; P=inner(P,m,3); y,x=np.mgrid[0:W,0:W]/W; top=m&((y<.30)|((x<.40)&(y<.40)))&(x<.512); low=m&~top&(x>.335); g=lambda v:int(v*W); d=g(.10)
    T_=near(P,top); xp=np.interp(np.arange(W)/W,[0,.325,.405,.9],[0,.325,.505,1.]); xp=cv2.GaussianBlur(xp[None].astype(np.float32),(1,1),0)[0]*W; XM=np.repeat(xp[None],W,0).astype(np.float32); YM=np.repeat(np.arange(W,dtype=np.float32)[:,None],W,1); disc=cv2.morphologyEx(top.astype(np.uint8),cv2.MORPH_OPEN,E3(61))>0; T=cv2.remap(T_.astype(np.float32),XM,YM,cv2.INTER_LINEAR).astype(np.float64); tm=cv2.remap(top.astype(np.float32),XM,YM,cv2.INTER_LINEAR)>.5; arm_=cv2.remap((top&~(y<.268)&~(y>.292)&(np.abs(y-.28)<.02)&(x>.30)).astype(np.float32),XM,YM,cv2.INTER_LINEAR)>.5; hue=cv2.remap(cv2.GaussianBlur(Lb(T_).astype(np.float32),(0,0),1),XM,YM,cv2.INTER_LINEAR); arm_&=(hue[...,2]>18)&(hue[...,0]<86); tm|=disc; keep_=(x<.31)|(disc&~arm_); T=np.where(keep_[...,None],T_,T); ma=np.float32([[1,0,-d],[0,1,0]]); L=cv2.warpAffine(P.astype(np.float32),ma,(W,W)).astype(np.float64); lm=cv2.warpAffine(low.astype(np.float32),ma,(W,W))>.5
    lm|=(cv2.morphologyEx(lm.astype(np.uint8),cv2.MORPH_CLOSE,E3(41))>0)&(y>.5); n=tm|lm; A=np.where(lm[...,None],L,T); A=inner(A,n,3); A,n=vmap(A,n,[0,0,.44,.44,.80,.715]); return lay('x-pleat-walnut',[(A[:,::-1],n[:,::-1],0,0)],True)
F['x-pleat-walnut']=pleat
def plaid():   # our own cushion body and weave; the check is drawn on it: 6 x 6 squares of green and yellow, a white and a purple line between them
    P,m=load(X('still-f150-orange-hopsack'),.5,True); P=inner(P,m); W=1024; ys,xs=np.nonzero(m); y0,y1,x0,x1=ys.min(),ys.max(),xs.min(),xs.max(); ar=np.arange(W)
    lf=np.array([np.nonzero(m[q])[0].min() if m[q].any() else 0 for q in ar],float); rt=np.array([np.nonzero(m[q])[0].max() if m[q].any() else 0 for q in ar],float); tp=np.array([np.nonzero(m[:,q])[0].min() if m[:,q].any() else 0 for q in ar],float); bt=np.array([np.nonzero(m[:,q])[0].max() if m[:,q].any() else 0 for q in ar],float)
    def fit(v,a,b,dg): q=np.arange(a,b); return np.polyval(np.polyfit((q-W/2)/W,v[q],dg),(ar-W/2)/W)
    l_=fit(lf,y0+60,y1-110,2); r_=fit(rt,y0+60,y1-110,2)-26; t_=fit(tp,x0+30,x1-30,3); b_=fit(bt,x0+30,x1-30,2); X_,Y_=np.meshgrid(ar,ar); u=(X_-l_[:,None])/(r_-l_)[:,None]; v=(Y_-t_[None])/(b_-t_)[None]; u=u-.03*np.sin(np.pi*u)*0
    lum=(P*FIELD)@np.array([.2126,.7152,.0722]); lo=cv2.GaussianBlur(lum.astype(np.float32),(0,0),9); sh=np.clip(lum/np.median(lum[m]),.05,3)**.8; tx=np.clip(lum/lo,.3,2)
    g=to_lin(np.array([128,136,62])/255.); yl=to_lin(np.array([226,180,98])/255.); wh=to_lin(np.array([222,214,196])/255.); pu=to_lin(np.array([122,98,128])/255.)
    n_=5.6; cu,cv_=u*n_+.35,v*n_+.45; ku=(np.floor(cu)%2).astype(float); kv=(np.floor(cv_)%2).astype(float); wv=np.clip((tx-1)*3.5+.5,0,1); wa=((X_//3+Y_//3)%2).astype(float); wa=cv2.GaussianBlur(wa.astype(np.float32),(0,0),.8)
    mix=(ku+kv)/2; mix=np.where(mix==.5,.30+.42*wa,mix)[...,None]; C=yl*(1-mix)+g*mix; fu,fv=cu-np.floor(cu),cv_-np.floor(cv_)
    ln=lambda f,a,b:np.clip((f-a)/.012+.5,0,1)*np.clip((b-f)/.012+.5,0,1)
    for f in (fu,fv): w1=(ln(f,0,.075)*(.62+.3*wa))[...,None]; w2=(ln(f,.925,1.)*(.50+.3*(1-wa)))[...,None]; C=C*(1-w1)+wh*w1; C=C*(1-w2)+pu*w2
    C=C*(1+.14*(noise2(W)-.5))[...,None]; Q=C*sh[...,None]/FIELD*1.02; return lay('plaid-green',[(Q,m,0,0)],False,1.4)
def noise2(W): r=np.random.default_rng(3).random((W,W)).astype(np.float32); a=cv2.GaussianBlur(r,(0,0),sigmaX=6,sigmaY=.8); b=cv2.GaussianBlur(r,(0,0),sigmaX=.8,sigmaY=6); q=a+b; return (q-q.min())/np.ptp(q)
F['plaid-green']=plaid
def ringb():   # the outline of the SKU drawn on our own walnut face: the hole inside the corner, a top edge almost straight, the body a little wider at the foot
    P,m=load(raw('ring-board'),.5,True); W=1024; g=P[int(.36*W):int(.86*W),int(.335*W):int(.60*W)].copy(); H0,W0=640,350; f=cv2.resize(g.astype(np.float32),(W0+60,H0+40),interpolation=cv2.INTER_CUBIC); lo=cv2.GaussianBlur(f,(0,0),40); f=f/lo*np.median(lo,(0,1)); 
    k=4; c=np.zeros(((H0+40)*k,(W0+60)*k),np.uint8); s=lambda *q:np.array([(x*k,y*k) for x,y in q],np.int32); yy=np.arange(0,H0+40)
    pts=[]; R=62   # board 32 x 17: corner circles, tangent hull; ring corner bigger and a little higher
    circ=[(20+58+18,20+70+26,58),(20+W0*.935-52,20+26+52,52),(20+W0-44,20+H0-44,44),(20+44,20+H0-44,44)]; al=[]
    for x,y,r in circ: t=np.linspace(0,2*np.pi,90); al+=list(zip(x+r*np.cos(t),y+r*np.sin(t)))
    hull=cv2.convexHull((np.array(al)*k).astype(np.int32)); cv2.fillPoly(c,[hull],255); cv2.circle(c,(int((20+80)*k),int((20+70)*k)),int(70*k),255,-1); c=(cv2.GaussianBlur(c,(0,0),7*k)>127).astype(np.uint8)*255; cv2.fillPoly(c,[hull],255); no=s((20+150,14),(20+W0-90,14),(20+W0-90,20+27),(20+160,20+27)); 
    hx_,hy=20+80,20+70; cv2.circle(c,(int(hx_*k),int(hy*k)),int(41*k),0,-1); a=cv2.resize(c,(W0+60,H0+40),interpolation=cv2.INTER_AREA).astype(np.float32)/255; mm=a>.5
    d=cv2.distanceTransform(mm.astype(np.uint8),cv2.DIST_L2,5); hgt=np.minimum(d,9.); hgt=9*np.sqrt(np.clip(1-(1-hgt/9)**2,0,1)); hgt=cv2.GaussianBlur(hgt.astype(np.float32),(0,0),1.5); gx=cv2.Sobel(hgt,cv2.CV_32F,1,0,ksize=3)/8; gy=cv2.Sobel(hgt,cv2.CV_32F,0,1,ksize=3)/8; nn=np.dstack([-gx,-gy,np.ones_like(gx)]); nn/=np.linalg.norm(nn,axis=2,keepdims=True); L=np.array([-.5,-.62,.75]); L/=np.linalg.norm(L); sh=np.clip(nn@L,0,1)/L[2]; f=f*(.42+.58*sh)[...,None]
    # thickness 1.8 cm seen on the right and the board turned by a perspective like the other boards
    hN,wN=mm.shape; N=1100; src=np.float32([[0,0],[wN,0],[wN,hN],[0,hN]]); dst=np.float32([[310,150],[735,122],[735,900],[310,862]]); 
    A=np.ones((N,N,3)); M_=np.zeros((N,N),bool)
    for q in range(26,-1,-1):
        T=cv2.getPerspectiveTransform(src,dst+np.float32([q*1.0,-q*.16])); wm=cv2.warpPerspective(mm.astype(np.float32),T,(N,N),flags=cv2.INTER_LINEAR)>.5
        ff=f if q==0 else np.ones_like(f)*np.median(f[mm],0)*(.56+.10*np.sin(q*.9)*.3+.05*(q<3)); w_=cv2.warpPerspective(ff.astype(np.float32),T,(N,N),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE); A=np.where(wm[...,None],w_,A); M_|=wm
    al_=cv2.GaussianBlur(A.astype(np.float32),(0,0),.7).astype(np.float64); A=recol(al_,M_,hx((50.,17.,26.)),1.,1.); A=inner(A,M_,3); return lay('ring-board',[(A[:,::-1] if 0 else A,M_,0,0)],False,1.5)
F['ring-board']=ringb
def chip():
    P,m=load(raw('chip-baskets')); P=inner(P,m,3); Y=np.arange(1024)[:,None]/1024; L=Lb(P); h=np.clip((.463-Y)/.004,0,1); Q=recol(P,m&(Y>.47),hx((63.,14.5,40.)),1.,1.); K=recol(P,m&(Y<.45),hx((29.,13.,15.)),1.,1.); return lay('chip-baskets',[(Q*(1-h[...,None])+K*h[...,None],m,0,0)],True)
F['chip-baskets']=chip
H_('rope-lightgrey',(58.,.5,1.)); F['x-halfshade-beige']=lambda: one('x-halfshade-beige',X('R-nordic-master-studio-still-curtains-2'),lab_=(76.,-.5,7.),sh=1.4)
