"""WHEEL-COLOR fixes 2, item 4 (2026-12-29), $0: the jute basket without the sage blanket baked round it, and the beige-khaki bedspread
closed behind the basket (its approved layer has a basket-shaped hole). HD_SCRATCH=<scratch with wc/wheels.json> python3.12 -B basket.py"""
import sys,os;R0=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../../..'));sys.path.insert(0,R0+'/scripts/render/wheel_color_2026_12_29')
from run import *
F=os.environ['HD_SCRATCH']+'/fix/'; O_='assets/renders/wheel-color-2026-12-29/modern-country-boy/layers/K-boy/'
el=lambda k:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*k+1,2*k+1))
m,base,rows,its,lg=frame('boy.modern-country'); sn=[r['slot'] for r in rows]; ib,ik=sn.index('bedspread'),sn.index('toy-basket')
sets=m['wheels']['bedspread']['sets']; kp=[x for k,x in sets.items() if 'khaki' in k][0]; B=its[ik][0]; Sg=its[ib][0]; Kh,KhS=WC.read(kp['layer']),WC.read(kp['shadow'])
# 1. the basket: jute is a>0, the sage is a<0; the dark rim is neutral
x0,y0,x1,y1=765,1060,1085,1505; c=B[y0:y1,x0:x1]; al=c[...,3]; q=WC.lab(cv2.GaussianBlur(c[...,:3],(0,0),.7))
jute=(q[...,1]>3.0)&(q[...,2]>11)&(al>100)
g=np.where(jute,cv2.GC_PR_FGD,cv2.GC_BGD).astype(np.uint8); g[cv2.erode(jute.astype(np.uint8),el(2))>0]=cv2.GC_FGD; g[(al>100)&~jute&(q[...,1]>1)]=cv2.GC_PR_BGD
k=(g==1)|(g==3); k=cv2.morphologyEx(k.astype(np.uint8),cv2.MORPH_OPEN,el(1)); n,lb,st,_=cv2.connectedComponentsWithStats(k); k=(lb==1+st[1:,4].argmax()).astype(np.uint8)
n,lb,st,_=cv2.connectedComponentsWithStats(1-k,connectivity=4)
for i in range(1,n):
    h=lb==i
    if st[i,4]<4000 and np.median(q[...,1][h])>-1.5: k[h]=1            # dark gaps of the coil are the basket's; a green hole is not
big=cv2.GaussianBlur(cv2.resize(k.astype(np.float32),None,fx=4,fy=4,interpolation=cv2.INTER_LINEAR),(0,0),4.5); a2=cv2.resize(np.clip((big-.5)*2.2+.38,0,1),(x1-x0,y1-y0),interpolation=cv2.INTER_AREA)
inn=cv2.erode(k,el(2)); _,ix=cv2.distanceTransformWithLabels(1-inn,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); yy,xx=np.nonzero(inn); tb=np.zeros((ix.max()+1,3),np.uint8); tb[ix[yy,xx]]=c[yy,xx,:3]
rgb=np.where((inn>0)[...,None],c[...,:3],np.where(((q[...,1]>4)&(k>0))[...,None],c[...,:3],tb[ix]))
na=np.minimum(np.rint(a2*255),al); f=np.clip((np.arange(y0,y1)-1385)/20,0,1)[:,None]     # the foot, with its contact shade, stays as approved
N=B.copy(); N[...,3]=0; na=na*(1-f)+al*f; N[y0:y1,x0:x1,:3]=np.rint(rgb*(1-f[...,None])+c[...,:3]*f[...,None]); N[y0:y1,x0:x1,3]=np.rint(na); N[N[...,3]==0]=0
# 2. the khaki bedspread behind it: the colour, light and weave of the khaki round the hole; only the extent is from the sage layer
sil=np.zeros(B.shape[:2],np.uint8); sil[y0:y1,x0:x1]=(al>0); a=Kh[...,3]
hole=cv2.dilate(((cv2.dilate(sil,el(6))>0)&(a<250)).astype(np.uint8),el(6)); hole[cv2.dilate(sil,el(9))==0]=0
Y,X=np.mgrid[:B.shape[0],:B.shape[1]]; hem=1262+np.clip((X-790)/290,0,1)*75
R_=(hole>0)&(Sg[...,3]>250)&(Y<hem); s=(slice(960,1420),slice(700,1160)); r=R_[s]
ok=((a[s]>250)&~r&(cv2.dilate(sil,el(9))[s]==0)).astype(np.float32); kl=WC.lin(Kh[s][...,:3]/255.); sl_=WC.lin(Sg[s][...,:3]/255.); sa=(Sg[s][...,3]>250).astype(np.float32)
def low(im,w,sg):
    o=0;d=0
    for z,e in ((sg,1),(sg*3,1e-2),(sg*9,1e-4)): o=o+e*cv2.GaussianBlur((im*w[...,None]).astype(np.float32),(0,0),z); d=d+e*cv2.GaussianBlur(w,(0,0),z)
    return o/np.maximum(d,1e-8)[...,None]
ky=(kl@WC.YW).astype(np.float32); kw=((a[s]>250)&(cv2.dilate(sil,el(9))[s]==0)).astype(np.float32); kf=np.where(kw>0,ky/np.maximum(low(np.repeat(ky[...,None],3,2),kw,9)[...,0],1e-4),1).astype(np.float32)
mv=lambda i,dx,dy:cv2.warpAffine(i,np.float32([[1,0,-dx],[0,1,-dy]]),i.shape[1::-1],borderValue=1); Xs=X[s]      # the weave of the khaki itself, from the cloth beside each handle
fold=np.where(Xs<930,mv(kf,30,-75),mv(kf,76,12))[...,None]; fill=low(kl,ok,9)*np.clip(fold,.6,1.5)
w=cv2.GaussianBlur(r.astype(np.float32),(0,0),1.6)[...,None]*(sa[...,None]); w=np.where(r[...,None]&(a[s][...,None]<250),1,w); w[~(cv2.dilate(sil,el(12))[s]>0)]=0
K2=Kh.copy(); aa=np.where(r,255,a[s]); old=np.where(a[s][...,None]>0,Kh[s][...,:3],0); K2[s]=np.dstack([np.where((aa>0)[...,None],np.rint(WC.srgb(np.clip(fill,0,1))*255*w+old*(1-w)),0),aa]).astype(np.uint8)
outs={'toy-basket/toy-basket-cj-jute-rope-cylinder-v2.png':N,'bedspread/bedspread-cj-six-layer-gauze-quilt-v2.png':K2}
for p,L in outs.items(): os.makedirs(os.path.dirname(R+O_+p),exist_ok=True); cv2.imwrite(R+O_+p,L,[cv2.IMWRITE_PNG_COMPRESSION,9])
# checks
b=(700,1000,1150,1300); fl=(0,0,2720,1530)
def sc(bs,bk,b=b):
    s_=(slice(b[1],b[3]),slice(b[0],b[2])); it=list(its);it[ib]=bs;it[ik]=bk; return WC.compose(base[s_],[(u[s_],v[s_]) for u,v in it],[g_[s_] for _,g_ in lg])
wh=WC.read(O_+'bedspread/bedspread-cj-muslin-grid-gauze-sage-160x220--wc-white.png'); Bs=its[ik][1]; nk=(N,Bs); ok_=its[ik]
al2=lambda L:L[...,3]>0
for nme,bs,bs2 in (('sage',its[ib],its[ib]),('khaki',(Kh,KhS),(K2,KhS)),('white',(wh,its[ib][1]),(wh,its[ib][1]))):
    A,C=sc(bs,ok_,fl),sc(bs2,nk,fl); reg=al2(B)|((K2!=Kh).any(2) if nme=='khaki' else False); d=np.abs(A.astype(int)-C).max(2); L=WC.lab(cv2.GaussianBlur(C,(0,0),1)); z=cv2.dilate(sil,el(3))>0
    LA=WC.lab(cv2.GaussianBlur(A,(0,0),1)); print(nme,'rnd2 outside',int(((d>0)&~reg).sum()),'changed',int((d>0).sum()),'green px near the basket before/after',int(((LA[...,1]<-4)&z).sum()),int(((L[...,1]<-4)&z).sum()),'max diff',d.max())
print('khaki px changed outside the basket silhouette+12:',int(((K2!=Kh).any(2)&(cv2.dilate(sil,el(12))==0)).sum()),'basket gates',WC.gates('toy-basket',N,Bs)['ok'],WC.gates('toy-basket',*ok_)['ok'],'khaki gates',WC.gates('bedspread',K2,KhS)['ok'],WC.gates('bedspread',Kh,KhS)['ok'])
two=lambda i:cv2.resize(i,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
cv2.imwrite(F+'b-x2.jpg',np.vstack([np.hstack([two(sc((Kh,KhS),ok_)),two(sc((K2,KhS),nk))]),np.hstack([two(sc(its[ib],nk)),two(sc((wh,its[ib][1]),nk))])]),[1,93])
rt=[(WC.read(x['layer']),WC.read(x['shadow'])) for k_,x in m['wheels']['toy-basket']['sets'].items() if 'rattan' in k_][0]
cv2.imwrite(F+'b-x1.jpg',np.hstack([sc((K2,KhS),nk,(300,800,1700,1530)),sc((K2,KhS),rt,(600,800,1250,1530))]),[1,93])
