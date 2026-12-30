
def pk4():
    o_=sdf3d.pumpkin; sdf3d.pumpkin=sdf3d.pumpkin4
    try: return pump()
    finally: sdf3d.pumpkin=o_
F['x-pumpkin']=pk4
def octa(P,m):
    P=inner(P,m); q=cv2.erode(m.astype(np.uint8),E3(7))>0; L=Lb(P)[...,0][q]; p=np.percentile(L,[1,6,50,85,99.5]); print('  L',p.round(0)); return tone(P,m,lambda x:np.interp(x,[0,p[0],p[1],p[2],p[3],p[4],100],[0,27,35.5,53,66,75,90]),18.5,26.,.6),m
F['octagon-tray']=lambda: one('octagon-tray',raw('octagon-tray'),op=octa,wall='slab')
def speck(P,m):
    P=inner(P,m); P=recol(P,m,hx((84.,-.4,4.7)),.7,1.); L=Lb(P).astype(np.float64); s_=cv2.GaussianBlur(L.astype(np.float32),(0,0),1.2); r=np.clip((s_[...,2]-13)/5,0,1)*np.clip((s_[...,1]-3)/3,0,1); r=cv2.GaussianBlur(r.astype(np.float32),(0,0),1.); L[...,0]=np.where(L[...,0]>50,50+(L[...,0]-50)*.86,L[...,0])*(1-r)+(L[...,0]*.74)*r; L[...,1]=L[...,1]*(1-r)+(L[...,1]*.72)*r; L[...,2]=L[...,2]*(1-r)+(L[...,2]*.55)*r; return un(L),m
F['speckled-dish']=lambda: one('speckled-dish',raw('speckled-dish'),op=speck,g=True,vs=.84,sh=1.4)
def padw4(P,m):
    P=inner(P,m); P=recol(P,m,hx((90.,.5,4.5)),1.,1.); L=Lb(P).astype(np.float64); w=cv2.GaussianBlur(m.astype(np.float32),(0,0),7); lo=cv2.GaussianBlur((L[...,0]*m).astype(np.float32),(0,0),7)/np.maximum(w,1e-3); f=np.clip((86-lo)/8,0,1); nl=lo*(1-f)+(85.5+(lo-60)*.10)*f; hi=L[...,0]-lo; L[...,0]=np.minimum(nl+hi*(1-.5*f)+1.*(1-f),99); return tone(un(L),m,lambda x:x,.5,4.5,.4),m
F['x-pad-ricewhite']=lambda: one('x-pad-ricewhite',X('still-f150-khaki-pad-raw'),op=padw4,wall='slab')
def pegs4():   # the one peg that nothing hides, its body made 1.38 longer along its own axis, four times with room between them
    P=cv2.imread(X('R-nordic-hall-studio-still-wall-hooks-1'))[...,::-1]/255.; P,_=ratio(P); z=4; Q=cv2.resize(P[170:250,340:450].astype(np.float32),None,fx=z,fy=z,interpolation=cv2.INTER_CUBIC); T=lambda x,y:np.array([(x-340)*z,(y-170)*z],float)
    u=np.array([1.,.205]); u/=np.linalg.norm(u); v=np.array([-u[1],u[0]]); fc=T(422.8,216.9); E0=np.array([(405,232),(404,226),(406,218),(411,210),(418,203),(427,198),(434,196.6),(439,200),(440,207),(437,217),(431,226),(424,233),(416,237),(409,236.5)],float); fp=np.array([T(*q) for q in E0],np.float32); el=cv2.fitEllipse(fp)
    WW,HH=860,520; O=np.array([600.,300.]); X_,Y_=np.meshgrid(np.arange(WW,dtype=float),np.arange(HH,dtype=float)); face=np.zeros((HH,WW),np.uint8); cv2.ellipse(face,((el[0][0]-fc[0]+O[0],el[0][1]-fc[1]+O[1]),(el[1][0]*.97,el[1][1]*.95),el[2]),1,-1); face=face>0
    dx,dy=X_-O[0],Y_-O[1]; t=dx*u[0]+dy*u[1]; s=dx*v[0]+dy*v[1]; fs=np.nonzero(face); s1,s2=s[fs].min()+1,s[fs].max()-1; S_=np.linspace(s1,s2,120); bk=np.array([t[face&(np.abs(s-q)<1.5)].min() for q in S_]); tb=np.interp(s,S_,bk); inside=(s>=s1)&(s<=s2)
    Lb_=z*68*1.38; sc,sr=(s1+s2)/2,(s2-s1)/2; t0=-Lb_-10*z; back=t0-13*z*np.sqrt(np.clip(1-((s-sc)/sr)**2,0,1)); body=inside&(t<=tb)&(t>=back); dist=tb-t; ln=36*z; ds=np.clip(dist*ln/(Lb_+24*z),0,ln)+3; mt=np.where(face,t,tb-ds); sm=s1+18+(np.clip(s,s1,s2)-s1)*(s2-s1-25)/(s2-s1); sx=np.where(face,(X_-O[0])*.82+fc[0],fc[0]+mt*u[0]+sm*v[0]); sy=np.where(face,(Y_-O[1])*.82+fc[1],fc[1]+mt*u[1]+sm*v[1])
    A=cv2.remap(Q,sx.astype(np.float32),sy.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype(np.float64); n=face|body; A=near(A,cv2.erode(n.astype(np.uint8),E3(15))>0); A*=(1-.22*np.clip((dist-Lb_+6*z)/(40*z),0,1)*body)[...,None]; pt=[]
    for j,(g,h) in enumerate(((1.,0),(.955,1),(1.03,2),(.98,3))): q=A*(1+.05*(noise2(1024)[h*90:h*90+HH,:WW]-.5))[...,None]*g; pt.append((q,n,j*132*z,-j*24*z))
    return lay('x-wood-pegs',pt,True,1.,.80)
F['x-wood-pegs']=pegs4
