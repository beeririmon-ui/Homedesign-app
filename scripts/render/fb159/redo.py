"""redo.py ($0): the approved recolours again on the CURRENT layer of their product. learn() reads the approved pair (source, recolour), redo() applies it or a colour measured on the SKU photo; key()/keyed()/clean() give a light cushion one clean outline."""
from lib import *
A='assets/renders/fb148-2026-12-25/';WCD='assets/renders/wheel-color-2026-12-29/'
CU='cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master'
def learn(src,wc):
    """from the approved pair: weight of the dye, L curve, ab(L out), ab(L in) of the source cloth"""
    s,w=src.astype(np.float32),wc.astype(np.float32)
    dy=(np.abs(s[...,:3]-w[...,:3]).max(2)>3)&(s[...,3]>250)
    co=cv2.erode(dy.astype(np.uint8),np.ones((5,5),np.uint8))>0
    qs,qw=lab(s)[co],lab(w)[co]
    def cur(x,y,n=100):
        o=np.full(n,np.nan);i=np.clip(x,0,n-1).astype(int)
        for v in range(n):
            t=i==v
            if t.sum()>40:o[v]=np.median(y[t])
        k=np.nonzero(~np.isnan(o))[0]
        o=np.interp(np.arange(n),k,o[k]);return blur(o[None],1.5)[0]
    return dict(dy=np.clip(np.abs(s[...,:3]-w[...,:3]).max(2)/6,0,1),L=cur(qs[:,0],qw[:,0]),sa=cur(qs[:,0],qs[:,1]),sb=cur(qs[:,0],qs[:,2]),oa=cur(qw[:,0],qw[:,1]),ob=cur(qw[:,0],qw[:,2]),med=np.median(qw,0),smed=np.median(qs,0))
f_=lambda c,x:np.interp(np.clip(x,0,99),np.arange(100),c)
def redo(src,wc,N,t=None,k=1.,full=False,tol=9,keep=True,fromwc=False,lab_=0):
    """N: the current layer in the source colour. t: (L,a,b) of the lit cloth wanted in the room, None = as approved"""
    m=learn(src,wc);q=lab(N);a=N[...,3]>0
    same=(np.abs(N[...,:3].astype(int)-src[...,:3]).max(2)<=2)&(src[...,3]>0)&a
    d=np.hypot(q[...,1]-f_(m['sa'],q[...,0]),q[...,2]-f_(m['sb'],q[...,0]))
    w=np.clip((tol*1.5-blur(d,.8))/(tol*.5),0,1)
    w=np.where(same,m['dy'],w) if not full else np.ones_like(w)
    if lab_:      # the layer holds only the cloth and its sewn label
        n,lb,sc,_=cv2.connectedComponentsWithStats(((w<.5)&a&(q[...,0]>40)).astype(np.uint8));z=np.zeros(a.shape,np.uint8)
        for i in range(1,n):
            if sc[i,4]>600: z[cv2.dilate((lb==i).astype(np.uint8),np.ones((3,3),np.uint8))>0]=1;print('label',sc[i])
        w=np.where(z>0,0.,1.)
    w=np.where(a,w,0);af=blur(a,.8);w=np.where(a,blur(w*a,.8)/np.maximum(af,1e-3),0)
    l1=f_(m['L'],q[...,0])
    if fromwc: l1=lab(wc)[...,0]
    # the curve gives the broad light, the weave comes from the layer itself
    if isinstance(t,str): t=tuple(m['med']);print('med',t)
    if t is None:
        l2=l1;aa,bb_=f_(m['oa'],l2),f_(m['ob'],l2)
    else:
        lm=np.median(l1[(w>.9)&(N[...,3]>250)])
        l2=t[0]*(np.maximum(l1,1)/lm)**k
        top=t[3] if len(t)>3 else 96
        l2=np.where(l2>top-6,top-6+6*(1-np.exp(-(l2-top+6)/6)),l2)
        f=np.clip(l2/t[0],.2,1.25)**.6*np.clip((100-l2)/(100-t[0]),.3,1)**.4
        aa,bb_=t[1]*f,t[2]*f
        if min(abs(t[1]),abs(t[2]))<3 and t[0]>78: aa,bb_=np.full_like(l2,t[1])+ (t[0]-l2)*.03,np.full_like(l2,t[2])+(t[0]-l2)*.10
    C=bgr(np.dstack([l2,aa,bb_]).astype(np.float32))
    if t is None and keep: C=np.where((same&(m['dy']>.0))[...,None],wc[...,:3],C)
    o=N.astype(np.float32).copy();o[...,:3]=N[...,:3]*(1-w[...,None])+C*w[...,None]
    o=np.clip(o+.5,0,255).astype(np.uint8);o[N[...,3]==0]=0
    g=(w>.9)&(N[...,3]>250);Q=lab(o)[g]
    return o,w,np.median(Q,0).round(1).tolist(),np.median(Q[Q[:,0]>np.percentile(Q[:,0],60)],0).round(1).tolist()
def cur(f,slot,prod,part=''):
    c=[x for x in ST[f]['slots'][slot]['opts'] if x['product'].startswith(prod) and part in x['layer']]
    return c[0]
P=lambda fo,fr,sl,n:f'{WCD}{fo}/layers/{fr}/{sl}/{n}.png'
S0=lambda fo,fr,sl,n:f'{A}{fo}/layers/{fr}/{sl}/{n}.png'
WA='bedspread-cj-waffle-gauze-fringe-150x200';PI='pillowcase-cj-pure-linen-envelope-pair-48x74';GR='bedspread-cj-muslin-grid-gauze-sage-160x220'
NM='assets/renders/master/nordic/fb128-2026-12-19/layers/'
# id: frame folder fr slot product colour, wc file, src file, part of the current layer, target, options
JOBS={
'jg-pea':('girl.japandi','japandi-girl','K-girl','cushions',CU,'pea-green','','',(53,-4.8,20,74),{'full':1,'k':.8}),
'jg-lin':('girl.japandi','japandi-girl','K-girl','cushions',CU,'linen','','',(68,3.0,13.5,88),{'full':1,'k':.72}),
'mb-pea':('boy.mediterranean','mediterranean-boy','K-boy','cushions',CU,'pea-green','','',None,{'full':1}),
'mb-lin':('boy.mediterranean','mediterranean-boy','K-boy','cushions',CU,'linen','','',None,{'full':1}),
'cg-lin':('girl.modern-country','modern-country-girl','K-girl','cushions',CU,'linen','','',None,{'full':1}),
'cg-ivo':('girl.modern-country','modern-country-girl','K-girl','cushions',CU,'ivory','','',(84,1.2,7.5),{'k':.7,'full':1}),
'cm1-ivo':('master-mb1.modern-country','modern-country-master','MB1','cushions',CU,'ivory','--f14','--v2--f14',(86,1,7.5),{'full':1,'k':.8}),
'cm0-ivo':('master.modern-country','modern-country-master','MB0','cushions',CU,'ivory','','',(86,1,7.5),{'k':.8,'full':1}),
'nm1-ivo':('master-mb1.nordic','nordic-master','MB1','cushions',CU,'ivory','','',(84,1.2,7.5),{'k':.8,'fromwc':True}),
'nm0-ivo':('master.nordic','nordic-master','MB0','cushions',CU,'ivory','','',(83,1.2,7.5),{'k':.8,'fromwc':True}),
'bb-lbr':('boy.boho','boho-boy','K-boy','bedspread',WA,'linen-brown','','200--f14b',None,{'lab_':1}),
'bb-cof':('boy.boho','boho-boy','K-boy','bedspread',WA,'coffee','','200--f14b',None,{'lab_':1}),
'bb-hay':('boy.boho','boho-boy','K-boy','pillowcase',PI,'hay-green','','',None,{}),
'mb-lbr':('boy.mediterranean','mediterranean-boy','K-boy','bedspread',WA,'linen-brown','','','med',{'k':1}),
'cb-whi':('boy.modern-country','modern-country-boy','K-boy','bedspread',GR,'white','-v2','',None,{}),
'bg-cof':('girl.boho','boho-girl','K-girl','bedspread',WA,'coffee','','200--f14',None,{}),
'bg-hay':('girl.boho','boho-girl','K-girl','pillowcase',PI,'hay-green','','',None,{}),
}
def run(j):
    f,fo,fr,sl,pr,co,sfx,part,t,kw=JOBS[j]
    a=J(REPO+'/status/wheel-color-2026-12-29.json');r=[x for x in a['FOR-QA-WHEEL-COLOR']+a['held_stock_unknown'] if x['frame']==f and x['slot']==sl and x['colour'].replace(' ','-')==co and x['card_id']==pr][0]
    w0=r['layer'];w1=w0[:-4]+sfx+'.png' if sfx!='--f14' else w0
    c=cur(f,sl,pr,part);kw=dict(kw);full=kw.pop('full',0)
    o,w,md,lit=redo(rd(r['source_layer']),rd(w1),rd(c['layer']),t,full=bool(full),**kw)
    return f,sl,r,c,w1,o,w,md,lit

def clean(f,sl,N,o,w,S_,r=7,sm=2.5,shr=1.0,strokes=None):
    """one smooth outline for a light cushion: the scraps round it go out, the shade that was baked in them goes to the shadow layer"""
    m=(w>.5).astype(np.uint8);el=lambda k:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*k+1,2*k+1))
    p=60;m=cv2.copyMakeBorder(m,p,p,p,p,cv2.BORDER_CONSTANT)
    m=cv2.morphologyEx(cv2.morphologyEx(m,cv2.MORPH_CLOSE,el(r)),cv2.MORPH_OPEN,el(r))[p:-p,p:-p]
    n,lb,sc,_=cv2.connectedComponentsWithStats(m);m=(lb==1+sc[1:,4].argmax()).astype(np.float32)
    M=np.clip((blur(m,sm)-.5)*sm*1.6+.5-(shr-1)*.0,0,1)
    a=M
    core=((M>.99)&(w>.95)&(o[...,3]>250)).astype(np.float32);core=cv2.erode(core,el(2))
    c=o[...,:3].astype(np.float32);fl=np.zeros_like(c);dn=np.zeros(M.shape,np.float32)
    for s,q in ((1.2,1),(4,1e-3),(12,1e-6)): fl+=q*blur(c*core[...,None],s);dn+=q*blur(core,s)
    c=np.where(core[...,None]>0,c,fl/np.maximum(dn,1e-9)[...,None])
    O=np.dstack([c,a*255]);O=np.clip(O+.5,0,255).astype(np.uint8);O[O[...,3]==0]=0
    x0,y0,x1,y1=bb(N,40);B=(x0,y0,x1,y1)
    A=crop(f,B,{sl:(N,S_)}).astype(np.float32).mean(2);U=crop(f,B,{sl:(np.zeros_like(N),S_)}).astype(np.float32).mean(2)
    v=((cv2.dilate((w>.03).astype(np.uint8),el(2))==0)&(N[...,3]>200))[y0:y1,x0:x1].astype(np.float32)
    R=np.clip(A/np.maximum(U,1),.35,1);R=np.where(v>0,R,0)
    nn=blur(R,2)+1e-3*blur(R,8);dd=blur(v,2)+1e-3*blur(v,8);far=cv2.dilate((N[...,3]>0).astype(np.uint8),el(3))[y0:y1,x0:x1]
    K=np.where((dd>1e-5)&(far>0),nn/np.maximum(dd,1e-9),1);K=blur(np.minimum(K,1),1.5)
    s2=S_.astype(np.float32).copy()
    if s2.ndim==2: s2[y0:y1,x0:x1]*=K
    else: s2[y0:y1,x0:x1,:3]*=K[...,None]
    return O,np.clip(s2+.5,0,255).astype(np.uint8)
def key(N,mode,a0,a1,lmin,r=3,sm=.9,ro=3,gr=0):
    """a green cushion on a warm bed: the weight of the dye is its own a* against the bed's; dark px under it are its shade and stay"""
    el=lambda k:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*k+1,2*k+1))
    q=lab(N);A_=blur(q[...,1] if mode=='a' else (2*q[...,1]-q[...,2])/np.maximum(q[...,0],15)*50,1.2);k=np.clip((a1-A_)/(a1-a0),0,1)*(N[...,3]>0)
    m=((k>.5)&(blur(q[...,0],1)>lmin)).astype(np.uint8);m=cv2.morphologyEx(cv2.morphologyEx(m,cv2.MORPH_CLOSE,el(r)),cv2.MORPH_OPEN,el(ro))
    m=cv2.dilate(m,el(gr)) if gr else m
    n,lb,sc,_=cv2.connectedComponentsWithStats(m);m=(lb==1+sc[1:,4].argmax()).astype(np.uint8)
    fl=m.copy();cn,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);cv2.drawContours(fl,cn,-1,1,-1)
    M=np.clip((blur(fl,sm+.6)-.5)*2.4+.5,0,1)
    return M

KEY={'cg-lin':('ab',-17,-9,7,8,1.6,1,1),'cg-ivo':('ab',-17,-9,7,8,1.6,1,1),'cm0-ivo':('a',-2.6,.2,7,6,1.4,3,1)}
def keyed(j,N,o_full):
    """o_full: dyed everywhere; the outline comes from the green itself, the rim inside it from the cloth beside it"""
    M=key(N,*KEY[j]);c=o_full[...,:3].astype(np.float32);core=cv2.erode(((M>.99)&(blur(lab(N)[...,0],.6)>(31 if j[:2]=='cm' else 27))).astype(np.uint8),np.ones((5,5),np.uint8)).astype(np.float32)
    if j[:2]=='cm': low=cv2.dilate((M<.5).astype(np.uint8),np.ones((13,1),np.uint8),anchor=(0,0))>0;core*=~(low&(cv2.erode(lab(N)[...,0],np.ones((3,3)))<50))
    sm=lambda x:x*core if x.ndim==2 else x*core[...,None]
    n=sum(q*blur(sm(c),s) for s,q in ((1.2,1),(4,1e-4),(12,1e-8)));d=sum(q*blur(core,s) for s,q in ((1.2,1),(4,1e-4),(12,1e-8)))
    c=np.where(core[...,None]>0,c,n/np.maximum(d,1e-14)[...,None])
    ln=lab(nr0:=N[...,:3].astype(np.float32));g=np.clip((3-ln[...,1])/3,0,1)*(cv2.dilate((M>.01).astype(np.uint8),np.ones((25,25),np.uint8)))
    neu=bgr(np.dstack([ln[...,0],ln[...,1]*(1-g)+3.2*g,ln[...,2]*(1-g)+9*g*np.clip(ln[...,0]/60,.3,1)]))
    und=cv2.dilate((M>.5).astype(np.uint8),np.ones((13,1),np.uint8),anchor=(0,12))>0 if j[:2]=='cm' else np.zeros(M.shape,bool)
    # green left in the room px just outside the outline: closed from the room px beyond
    nr=neu;v=((M<.01)&(cv2.dilate((M>.3).astype(np.uint8),np.ones((5,5),np.uint8))==0)&(N[...,3]>200)&~(und&(cv2.erode(ln[...,0],np.ones((3,3)))<50))).astype(np.float32)
    n=sum(q*blur(nr*v[...,None],s) for s,q in ((1.2,1),(4,1e-4),(12,1e-8)));d=sum(q*blur(v,s) for s,q in ((1.2,1),(4,1e-4),(12,1e-8)))
    nr=np.where((v>0)[...,None]|(d<1e-9)[...,None],nr,n/np.maximum(d,1e-14)[...,None])
    ok=((v>0)|(d>1e-10)).astype(np.float32)*N[...,3]/255          # room px kept by the cut; none there: the layer ends at the cushion
    if j[:2]=='cg':          # the wall and the pillows behind the top edge change with the wheel: that part of the margin goes
        k_=np.ones((25,1),np.uint8);up=cv2.dilate((M>.5).astype(np.uint8),k_,anchor=(0,0));dn=cv2.dilate((M>.5).astype(np.uint8),np.ones((61,1),np.uint8),anchor=(0,60));xs=np.nonzero(M.max(0)>.5)[0]
        ok*=1-blur((up*(1-dn)).astype(np.float32)*0+((up>0)&(dn==0)),.6)
    a=M+(1-M)*ok;C=(c*M[...,None]+nr*((1-M)*ok)[...,None])/np.maximum(a,1e-4)[...,None]
    o=np.dstack([C,a*255]);o=np.clip(o+.5,0,255).astype(np.uint8);o[o[...,3]==0]=0
    return o
