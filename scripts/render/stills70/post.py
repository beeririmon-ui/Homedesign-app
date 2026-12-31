"""post.py [id ...]: the studio post of the stills of 2026-12-31 (stills30/flat.py: the raw divided by its own backdrop field), with
the mirror for the shadow side, the set's plate sizes, one soft wall shadow for the lamps and the shadow's fade. Nothing is drawn."""
import os,sys,json
W=os.environ.get('W70','/tmp/claude-0/s/413234451779/scratchpad/stills70/');S=W+'st/';os.environ['W_STILLS30']=S
sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(__file__),'../stills30')))
import numpy as np,cv2,flat as F
E=lambda n:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n))
K={'avocado-lumbar':dict(gain=(37.8,-6.2,22.5,33.5,-4.1,23.5),vs=.95,fade=190),'jute-band':dict(fill=.68,fade=190,poly=[[600,90],[858,122],[856,180],[849,280],[845,380],[848,450],[854,530],[858,630],[870,700],[885,760],[892,820],[908,850],[912,865],[890,868],[860,874],[600,880]]),
 'clay-low':dict(flip=1,fill=.68,fade=175),'globe-lamp':dict(flip=1,wall=(30,44,17,.17),fill=.70),'beam-lamp':dict(flip=1,wall=(26,38,15,.17),fill=.72,ab=.86),'straw-plates':dict(lift=.013,fill=.76,wall=(17,20,9,.30),plates={'bottom':.83,'top':1.05})}
def solid(m):
    c,_=cv2.findContours(cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,E(9)),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);o=np.zeros(m.shape,np.uint8);cv2.drawContours(o,c,-1,1,-1);return o>0
def run(i):
    k=K[i];p=S+f'raw/{i}.png';im=cv2.imread(p)[...,::-1]/255.;R,_=F.ratio(im);m=F.segm(p)
    if 'poly' in k: q=np.zeros(m.shape,np.uint8);cv2.fillPoly(q,[np.array(k['poly'],np.int32)],1);m=m|(q>0)
    m=solid(m)
    if k.get('plates'):                                   # each plate with its own shadow about its centre, the set's sizes as sold
        n,lb,st,ce=cv2.connectedComponentsWithStats(m.astype(np.uint8));ids=[z for z in range(1,n) if st[z,4]>5000];assert len(ids)==4
        for w,z in (('bottom',max(ids,key=lambda z:ce[z][1])),('top',min(ids,key=lambda z:ce[z][1]))):
            f=k['plates'][w];me=(lb==z);oth=m&~me;own=cv2.distanceTransform((~me).astype(np.uint8),2,5);d2=cv2.distanceTransform((~oth).astype(np.uint8),2,5)
            zone=np.clip((d2-own)/16+.5,0,1)*np.clip((46-own)/22,0,1);zone[me]=1;zone=zone.astype(np.float32)
            cx,cy=ce[z];cy2=cy-(1-f)*.5*st[z,3] if w=='bottom' else cy;M=np.float32([[f,0,cx-f*cx],[0,f,cy2-f*cy]]);w_=lambda a:cv2.warpAffine(a.astype(np.float32),M,m.shape[::-1],flags=cv2.INTER_AREA if f<1 else cv2.INTER_CUBIC)
            wz=w_(zone);wR=1+w_((R-1)*zone[...,None]);R=1+(R-1)*(1-zone[...,None]);mm=w_(me)>.5
            R=np.where(mm[...,None],wR,R*np.where(wz[...,None]>0,wR,1));m=oth|mm
    if k.get('flip'): R,m=R[:,::-1].copy(),m[:,::-1].copy()
    if k.get('vs'): z=(R.shape[1],int(R.shape[0]*k['vs']));R=cv2.resize(R.astype(np.float32),z,interpolation=cv2.INTER_AREA).astype(np.float64);m=cv2.resize(m.astype(np.uint8),z,interpolation=0)>0
    o,mo,sc=F.frame(R,m,k.get('fill',.72));o=F.quiet(o,mo);o=np.where(mo[...,None],o,np.minimum(o,1));d=cv2.distanceTransform((~mo).astype(np.uint8),2,5);N=1024
    if k.get('wall'):
        dx,dy,sg,a=k['wall'];sh=cv2.warpAffine(mo.astype(np.float32),np.float32([[1,0,dx],[0,1,dy]]),(N,N));sh=.75*cv2.GaussianBlur(sh,(0,0),sg)+.25*cv2.GaussianBlur(sh,(0,0),sg*.45)
        tone=1-a*sh[...,None]*np.array([.84,1.,1.22]);t=np.clip((d-.6)/1.6,0,1)[...,None];o=np.where(mo[...,None],o,o*(1-t)+tone*t)
    elif k.get('fade'): t=np.clip(d/k['fade'],0,1);o=1+(o-1)*np.where(mo,1,.5+.5*np.cos(np.pi*t))[...,None]
    a=cv2.GaussianBlur(mo.astype(np.float32),(0,0),.9)[...,None]
    if k.get('gain'):                                     # one gain per channel in linear light: the SKU photo's colour, a dye change
        f=lambda c:F.to_lin(cv2.cvtColor(np.float32([[c]]),cv2.COLOR_Lab2RGB)[0,0].astype(np.float64));v=k['gain'];o=o*(1-a)+o*(f(v[:3])/f(v[3:]))*a
    if k.get('ab'): L=F.lab(F.to_srgb(o*F.FIELD));L[...,1:]*=k['ab'];o=o*(1-a)+F.to_lin(np.clip(cv2.cvtColor(L,cv2.COLOR_Lab2RGB),0,1).astype(np.float64))/F.FIELD*a
    if k.get('lift'): o=o+(1-np.clip(o/.25,0,1))*k['lift']*a
    if k.get('wall') : e=cv2.GaussianBlur(cv2.erode(mo.astype(np.uint8),E(3)).astype(np.float32),(0,0),.7)[...,None];rim=(cv2.dilate(mo.astype(np.uint8),E(5))>0)[...,None];o=np.where(rim,o*np.maximum(e,.0)+cv2.GaussianBlur(o.astype(np.float32),(0,0),.7)*(1-e),o)
    o=F.tidy(o,mo);F.save(o,S+f'out/{i}.png');cv2.imwrite(S+f'out/{i}-mask.png',mo.astype(np.uint8)*255);return F.check(i,None,None,sc)
if __name__=='__main__':
    for i in sys.argv[1:] or K: run(i)
