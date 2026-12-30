
def tone(P,m,f,a=None,b=None,ka=.35):
    """lightness curve on the product; a and b pulled to the SKU's, ka of their own variation kept"""
    L=Lb(P).astype(np.float64); L0=L.copy(); L[...,0]=f(L[...,0]); q=cv2.erode(m.astype(np.uint8),E3(7))>0
    if a is not None: L[...,1]=a+(L[...,1]-np.median(L[...,1][q]))*ka; L[...,2]=b+(L[...,2]-np.median(L[...,2][q]))*ka
    return un(L)
def opal():
    P,m=load(raw('goose-opal-2'),.06); W=1024; P=inner(P,m,3); Y,X=np.mgrid[0:W,0:W].astype(np.float64); cx=674.5; m2=m&~((Y>499)&(X>490)); P0=near(P,m2)
    cy,a,b,e=640.,158.5,133.,2.12; hw=np.maximum(a*np.clip(1-np.abs((Y-cy)/b)**e,0,None)**(1/e),np.where((Y>494)&(Y<cy),57.-np.clip(Y-520,0,None)*2,0)); g=(np.abs(X-cx)<hw)&(Y>494)&(Y<cy+b)
    r=np.array([np.nonzero(m[int(q)]&(X[0]>490))[0] if False else 0 for q in range(1)]); ys=505+(np.clip(Y,507,773)-507)*(706-505)/266.; row=np.array([(np.ptp(np.nonzero(m[q,490:860])[0]) if m[q,490:860].any() else 0)/2 for q in range(W)],float); row=np.interp(np.arange(W),[497,515,535,560,585,613,650,680,706,720],[56,58,100,133,151,157,151,133,104,88]); hs_=np.interp(ys,np.arange(W),row)
    xs=cx+np.clip((X-cx)/np.maximum(hw,1),-1,1)*hs_*.93; Q=cv2.GaussianBlur(P,(0,0),2.5); Q=cv2.remap(Q.astype(np.float32),xs.astype(np.float32),ys.astype(np.float32),cv2.INTER_CUBIC).astype(np.float64); Q=cv2.GaussianBlur(Q,(0,0),1.5); rr=np.clip(np.hypot((X-cx)/a,(Y-cy)/b),0,1); Q*=(1-.10*rr**6)[...,None]
    n=m2|g; Q=near(Q,cv2.erode(g.astype(np.uint8),E3(5))>0); A=np.where(((cv2.dilate(g.astype(np.uint8),E3(25))>0)&~(m2&(Y<=499))&(Y>494)&(X>490))[...,None],Q,P0); A,n=A[:,::-1],n[:,::-1]; w=np.ptp(np.nonzero(n)[1]); return lay('goose-opal-pair',[(A,n,0,0),(A,n,w*1.12,w*.1)],True,1.,.76)
F['goose-opal-pair']=opal
def bunny3(P,m):
    N,m=bunny(P,m); L=Lb(N).astype(np.float64); Y=np.arange(1024)[:,None]/1024; w=np.clip((L[...,1]-3.4)/1.2,0,1)*(Y<.306); w=cv2.dilate(w.astype(np.float32),E3(5)); w=cv2.GaussianBlur(w,(0,0),1.2)*(Y<.31); L[...,1]=L[...,1]*(1-w)+3.2*w; L[...,2]=L[...,2]*(1-w)+10.5*w; ear=(Y<.31); lo=78+(L[...,0]-78)*.35; L[...,0]=np.where(ear&(L[...,0]<78),lo,L[...,0]); return un(L),m
F['toy-bunny']=lambda: one('toy-bunny',raw('toy-bunny'),op=bunny3,thr=.12)
def branch3():
    P,m=load(X('still-f150-branch-ball'),.1); W=1024; Y,Xx=np.mgrid[0:W,0:W]; ap=np.zeros(m.shape,np.uint8); cv2.fillPoly(ap,[np.array([412,326,403,353,391,380,379,420,371,460,366,490,362,530,361,580,361,700,363,718,366,721,398,721,403,714,403,580,404,530,410,480,422,420,434,380,455,328]).reshape(-1,2)],1)
    B=m&(((Xx>481)&(Y>307))|((Xx>422)&(Y>468))); n_,l_,t_,_=cv2.connectedComponentsWithStats(B.astype(np.uint8)); B=l_==1+int(np.argmax(t_[1:,4])); B=cv2.morphologyEx(B.astype(np.uint8),cv2.MORPH_CLOSE,E3(9))>0; A=(m&~B&(Y<=330))|(ap>0); A=cv2.GaussianBlur(A.astype(np.float32),(0,0),2)>.5; A&=~B|(Y<312); B|=m&(Xx>540)&(Xx<600)&(Y>290)&(Y<330)
    PA=near(P,cv2.erode(A.astype(np.uint8),E3(7))>0); PB=inner(P,B,3); H=[0,0,.27,.27,.34,.326,.42,.378,.7051,.565]; TA,ta=vmap(PA,A,H); bot=np.nonzero(ta)[0].max()
    c=np.zeros_like(m); c[728:1016,374:398]=True; q=Lb(P); c&=(q[...,0]<78)&(q[...,2]>12); c=cv2.morphologyEx(c.astype(np.uint8),cv2.MORPH_CLOSE,E3(7))>0; PC=near(P,cv2.erode(c.astype(np.uint8),E3(3))>0); hh=286; C=np.ones((bot+3*hh,W,3)); cm=np.zeros((bot+3*hh,W),bool)
    xa=lambda y:np.median(np.nonzero(c[y:y+8])[1]); dx=0
    for j in range(3):
        s=slice(bot-3+j*hh,min(bot-3+(j+1)*hh,len(C))); k=s.stop-s.start; C[s]=np.roll(PC[728:728+k],int(dx),1); cm[s]=np.roll(c[728:728+k],int(dx),1); dx+=xa(1004)-xa(730)
    f=lambda Z:Z[:,::-1]; return lay('x-branch-ball',[(f(TA),f(ta),0,0),(f(PB),f(B),0,0),(f(C),f(cm),0,0)],True,1.,nb=2)
F['x-branch-ball']=branch3
def pump3(P,m):
    P=inner(P,m); P=recol(P,m,hx((66.,.7,16.)),1.,1.); return tone(P,m,lambda L:np.where(L<55,np.maximum(63+(L-55),20),67+(L-66)*.36),.7,16.,.5),m
F['round-pump-greige']=lambda: one('round-pump-greige',raw('round-pump-greige'),flip=bool(recipes.R['round-pump-greige'][1].get('flip')),op=pump3,hs=1.14,sh=1.4)
def rope3(P,m):
    P=inner(P,m); P=recol(P,m,hx((58.,1.,-1.)),1.,1.); return tone(P,m,lambda L:np.where(L<48,L,48+(L-48)*.52),1.,-1.,.4),m
F['rope-lightgrey']=lambda: one('rope-lightgrey',raw('rope-basket'),op=rope3,sh=1.5)
def padw(P,m):
    P=inner(P,m); P=recol(P,m,hx((90.,.5,4.5)),1.,1.); L=Lb(P).astype(np.float64); w=cv2.GaussianBlur(m.astype(np.float32),(0,0),7); lo=cv2.GaussianBlur((L[...,0]*m).astype(np.float32),(0,0),7)/np.maximum(w,1e-3); f=np.clip((86-lo)/8,0,1); nl=lo*(1-f)+(83.+(lo-60)*.12)*f; hi=L[...,0]-lo; L[...,0]=np.minimum(nl+hi*(1-.45*f)+1.*(1-f),99); return tone(un(L),m,lambda L:L,.5,4.5,.4),m
F['x-pad-ricewhite']=lambda: one('x-pad-ricewhite',X('still-f150-khaki-pad-raw'),op=padw,sh=1.4)
def pegs3():   # the one peg that nothing hides, its body made 1.38 longer along its own axis, four times with room between them
    P=cv2.imread(X('R-nordic-hall-studio-still-wall-hooks-1'))[...,::-1]/255.; P,_=ratio(P); z=4; Q=cv2.resize(P[170:250,340:450].astype(np.float32),None,fx=z,fy=z,interpolation=cv2.INTER_CUBIC); T=lambda x,y:np.array([(x-340)*z,(y-170)*z],float)
    u=np.array([1.,.205]); u/=np.linalg.norm(u); v=np.array([-u[1],u[0]]); fc=T(422.8,216.9); E0=np.array([(405,232),(404,226),(406,218),(411,210),(418,203),(427,198),(434,196.6),(439,200),(440,207),(437,217),(431,226),(424,233),(416,237),(409,236.5)],float); fp=np.array([T(*q) for q in E0],np.float32); el=cv2.fitEllipse(fp)
    WW,HH=860,520; O=np.array([600.,300.]); X_,Y_=np.meshgrid(np.arange(WW,dtype=float),np.arange(HH,dtype=float)); face=np.zeros((HH,WW),np.uint8); cv2.ellipse(face,((el[0][0]-fc[0]+O[0],el[0][1]-fc[1]+O[1]),(el[1][0]*.97,el[1][1]*.95),el[2]),1,-1); face=face>0
    dx,dy=X_-O[0],Y_-O[1]; t=dx*u[0]+dy*u[1]; s=dx*v[0]+dy*v[1]; fs=np.nonzero(face); s1,s2=s[fs].min()+1,s[fs].max()-1; S_=np.linspace(s1,s2,120); bk=np.array([t[face&(np.abs(s-q)<1.5)].min() for q in S_]); tb=np.interp(s,S_,bk); inside=(s>=s1)&(s<=s2)
    Lb_=z*68*1.38; sc,sr=(s1+s2)/2,(s2-s1)/2; t0=-Lb_-10*z; back=t0-13*z*np.sqrt(np.clip(1-((s-sc)/sr)**2,0,1)); body=inside&(t<=tb)&(t>=back); dist=tb-t; ln=36*z; ds=np.clip(dist*ln/(Lb_+24*z),0,ln)+3; mt=np.where(face,t,tb-ds); sm=s1+18+(np.clip(s,s1,s2)-s1)*(s2-s1-25)/(s2-s1); sx=np.where(face,X_-O[0]+fc[0],fc[0]+mt*u[0]+sm*v[0]); sy=np.where(face,Y_-O[1]+fc[1],fc[1]+mt*u[1]+sm*v[1])
    A=cv2.remap(Q,sx.astype(np.float32),sy.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float64); n=face|body; A=near(A,cv2.erode(n.astype(np.uint8),E3(15))>0); A*=(1-.22*np.clip((dist-Lb_+6*z)/(40*z),0,1)*body)[...,None]; pt=[]
    for j,(g,h) in enumerate(((1.,0),(.955,1),(1.03,2),(.98,3))): q=A*(1+.05*(noise2(1024)[h*90:h*90+HH,:WW]-.5))[...,None]*g; pt.append((q,n,j*132*z,-j*24*z))
    return lay('x-wood-pegs',pt,True,1.,.80)
F['x-wood-pegs']=pegs3
F['ring-chamberstick']=lambda: (lambda P,m: lay('ring-chamberstick',[(P/FIELD,m,0,0)],False,1.5))(*body(0,sdf3d.stick3))
def pk3():
    o_=sdf3d.pumpkin; sdf3d.pumpkin=sdf3d.pumpkin3
    try: return pump()
    finally: sdf3d.pumpkin=o_
F['x-pumpkin']=pk3
