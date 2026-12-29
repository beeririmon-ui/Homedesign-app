"""WHEEL-COLOR fixes 2 (2026-12-29), $0: three throws/towels dyed again, the target measured in the SKU photo (median Lab, white balance as in the photo)
and the warmth of the room measured on a neutral surface beside the product. HD_SCRATCH=<scratch with wc/wheels.json> python3.12 -B recolour.py"""
import sys,os;R0=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../../..'));sys.path.insert(0,R0+'/scripts/render/wheel_color_2026_12_29')
from run import *
F=os.environ['HD_SCRATCH']+'/fix/'
# frame, colour: target inside the bands (5-97) of the SKU photo Lab, which are 66.7..79.7/3.3..1.7/6.3..4.2, 58.5..77.1/-2.8/12.8..10.2, 73.1..88.4/3.2..1.8/11..6.5; the correction pass, warmth of the room (linear B and R over G on a neutral surface), out
T_={('bath.mediterranean','linen'):((74.9,2.4,6.0),(.97,1.01),'mediterranean-bath/%s/B2/hand-towel/'),
    ('master-mb1.modern-country','matcha green'):((69.4,-3.6,10.8),(.97,1.0),'modern-country-master/%s/MB1/bench-throw/'),
    ('master-mb1.nordic','beige'):((83.8,3.1,8.8),(.96,1.02),'nordic-master/%s/MB1/bench-throw/')}
NEUTRAL={'bath.mediterranean':[(2250,900,40),(2600,1000,30),(2250,1200,30)],'master-mb1.modern-country':[],'master-mb1.nordic':[(700,1300,40),(850,1130,20)]}
def lit(N,a,b):
    l=WC.lab(N[...,:3])[N[...,3]>250]; lo,hi=np.percentile(l[:,0],[a,b]); return np.median(l[(l[:,0]>=lo)&(l[:,0]<=hi)],0).round(1).tolist()
def redo(fr,col):
    t,(cb,cr),d=T_[(fr,col)]; job=next(j for j in J if j[0]==fr and j[4]==col); r=make(job); L=r['L']; wt=r['w'].copy()
    if col=='linen':      # the orange rim of the source that the mask left out (below the brass ring)
        q=WC.lab(L[...,:3]); w=((q[...,1]>5)&(q[...,2]>12)&(L[...,3]>0)).astype(np.float32); w[:912]=0; w=cv2.GaussianBlur(cv2.dilate(w,np.ones((3,3),np.uint8)),(0,0),.8); w[:908]=0; wt=np.maximum(wt,np.where(L[...,3]>0,w,0))
    c=np.array([cb,1,cr]); c/=c@WC.YW; tl_=WC.lab_lin(t); tg=tl_*c*float(r['Q']@WC.YW)
    N,g,cl=WC.dye(L,WC.lab_lin(r['cur']),tg,wt); 
    return r,N,g,cl,t,d
if __name__=='__main__':
    ims=[]
    for (fr,col) in T_:
        r,N,g,cl,t,d=redo(fr,col); m,base,rows,its,lg=frame(fr); src=r['src']['layer']; name=os.path.basename(src)[:-4]+'--wc-'+col.replace(' ','-')
        old=WC.read(B_+d%'layers'+name+'.png') if (B_:='assets/renders/wheel-color-2026-12-29/') else 0
        p=R+B_+d%'layers'+name+'-v2.png'; cv2.imwrite(p,N,[cv2.IMWRITE_PNG_COMPRESSION,9])
        full=(0,0)+tuple(m['canvas']); A=scene(fr,r['i'],its[r['i']],full);C=scene(fr,r['i'],(N,r['S']),full);O=scene(fr,r['i'],(old,r['S']),full);S0=scene(fr,r['i'],(L_:=r['L'],r['S']),full)
        out=int(((C!=S0).any(2)&~(r['L'][...,3]>0)).sum()); a0=int((N[...,3]!=r['L'][...,3]).sum())
        for n,z in (('before',old),('after',N)): print(fr,col,n,'mid',lit(z,30,80),'lit',lit(z,80,97),'med',lit(z,0,100))
        print('   SKU',t,'src mid',lit(r['L'],30,80),'lit',lit(r['L'],80,97),'rnd2',out,'alpha',a0,'unmasked',int(((r['w']<.5)&(r['L'][...,3]>60)).sum()),'gates',WC.gates(rows[r['i']]['slot'],N,r['S'])['ok'],'clip',cl)
        for x,y,q in NEUTRAL[fr]: print('   neutral',(x,y),np.median(WC.lab(C[y-q:y+q,x-q:x+q]).reshape(-1,3),0).round(1))
        x0,y0,x1,y1=crop_of(r['L']); v=[]
        for i in (S0,O,C): i=i[y0:y1,x0:x1]; f=700/i.shape[0]; v.append(cv2.resize(i,None,fx=f,fy=f,interpolation=cv2.INTER_AREA))
        cv2.imwrite(F+'c-%s.jpg'%fr,np.hstack(v),[1,92]); X=C[y0:y1,x0:x1]; cv2.imwrite(F+'x2-%s.jpg'%fr,cv2.resize(X,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC),[1,92])
        cv2.imwrite(F+'x1-%s.jpg'%fr,cv2.resize(C,(1360,765),interpolation=cv2.INTER_AREA),[1,92])
