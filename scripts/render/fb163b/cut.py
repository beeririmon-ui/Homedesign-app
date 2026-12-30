"""cut.py ($0): each toy cut from its own grey shot: colour in the light of the grey field taken out, soft alpha, edge px from just inside. -> cut/<id>.npz (P linear rgb 0-1, a)"""
import sys,os; sys.path.insert(0,'/home/user/homedesign-app/scripts/render/stills30')
import cv2,numpy as np
from flat import ratio,to_lin,to_srgb,lab,near
import flat
W=os.environ.get('W163','/tmp/claude-0/s/413234451779/scratchpad/fb163b/'); os.makedirs(W+'cut',exist_ok=True); E=lambda n:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n))
SRC={'bus':'bus-t2','bunny-dress':'bunny-dress-t3d','bunny-striped':'bunny-striped-t2','lion':'lion','monkey':'monkey-t3'}
FG={'bunny-dress':[[(446,864),(515,842),(560,858),(638,890),(652,852),(662,826),(678,820),(690,836),(691,900),(681,944),(667,961),(650,960),(560,923)],[(545,846),(640,836),(690,852),(760,874),(778,815),(792,808),(812,830),(817,870),(808,930),(792,940),(700,905),(692,900),(640,882)],[(int(491+86*np.cos(t)),int(383+87*np.sin(t))) for t in np.linspace(0,6.28,60)]],
'bunny-striped':[[(485,865),(500,845),(535,840),(612,893),(630,840),(648,834),(668,850),(669,900),(655,950),(642,972),(620,968),(560,930)]],'lion':[[(415,514),(440,520),(404,690),(385,718),(324,722),(332,650),(366,560)]]}
BG={'bunny-striped':[[(545,848),(600,860),(622,850),(630,842),(626,868),(612,886),(560,860)]],'bus':[[(312,679),(482,692),(500,765),(230,765),(236,712),(275,700)],[(655,714),(768,719),(792,714),(810,760),(570,765),(585,741),(625,730)]]}
G0=to_lin(np.array([0x8B,0x8A,0x88])/255.)
def hue(i,P):      # main colours moved to what was read on the SKU photos (numbers only)
    L=lab(to_srgb(np.clip(P,0,1))); a,b=L[...,1].copy(),L[...,2].copy(); r=lambda v,lo,hi:np.clip((v-lo)/(hi-lo),0,1)
    if i=='bus': w=r(L[...,0],34,46); L[...,1]=a*(.9*w+.8*(1-w)); L[...,2]=b*(.93*w+.62*(1-w)); L[...,0]+=3.5*(1-w)
    if i=='lion': y=r(b,38,46)*(1-r(a,20,26)); t=r(b,12,18)*(1-r(b,34,42))*(1-r(a,15,20)); L[...,1]=a-6.*y-3.*t; L[...,2]=b+2*y-4*t
    if i=='monkey': y=r(b,32,40)*(1-r(a,22,28)); L[...,1]=a-3.*y; L[...,2]=b+5*y
    if i=='bunny-striped': w=(1-r(np.abs(b),12,18))*r(L[...,0],50,65); L[...,1]=a+1.6*w
    return np.clip(to_lin(np.clip(cv2.cvtColor(np.float32(L),cv2.COLOR_Lab2RGB),0,1).astype(np.float64)),0,None).astype(np.float32)
def cut(i):
    im=cv2.imread(W+f'raw/{SRC[i]}.png')[...,::-1]/255.; N=im.shape[0]; l=to_lin(im); r0=cv2.absdiff(cv2.GaussianBlur(lab(im.astype(np.float32)),(0,0),1.5),np.tile(np.median(lab(im.astype(np.float32))[:,:40],1,keepdims=True),(1,N,1)).astype(np.float32)); rough=cv2.morphologyEx(((r0[...,0]>9)|(np.hypot(r0[...,1],r0[...,2])>6)).astype(np.uint8),cv2.MORPH_OPEN,E(9)); ratio(im,3,keep=cv2.dilate(rough,E(61))==0); F=ratio.F; P=l/F*G0; L=lab(to_srgb(P)); q=np.stack([cv2.GaussianBlur(L[...,c],(0,0),1.2) for c in range(3)],-1); b=lab(to_srgb(G0[None,None]).astype(np.float32))[0,0]
    ch=np.hypot(q[...,1]-b[1],q[...,2]-b[2]); hp=np.abs(L[...,0]-cv2.GaussianBlur(L[...,0],(0,0),3)); tx=cv2.GaussianBlur(hp,(0,0),3)
    dk=(ch<(9 if i=='bus' else 8))&(q[...,0]<b[0]-6)&(np.mgrid[0:N,0:N][0]>(.8*N if i!='bus' else 9999)); s=(((ch>7)|(q[...,0]>b[0]+8))&~dk).astype(np.uint8); s=cv2.morphologyEx(cv2.morphologyEx(s,cv2.MORPH_OPEN,E(5)),cv2.MORPH_CLOSE,E(9)); n,lb,st,_=cv2.connectedComponentsWithStats(s); s=np.isin(lb,[z for z in range(1,n) if st[z,4]>.01*st[1:,4].max() and st[z,1]>.03*N]).astype(np.uint8)
    
    for p in FG.get(i,[]): cv2.fillPoly(s,[np.int32(p)],1)
    for p in BG.get(i,[]): cv2.fillPoly(s,[np.int32(p)],0)
    inv=1-s; n,lb,st,_=cv2.connectedComponentsWithStats(inv)
    for z in range(1,n):
        hole=lb==z
        if st[z,4]<(.0006 if i!='bus' else 40/N/N)*N*N or (i!='bus' and np.median(ch[hole])>4.5 ): s[hole]=1
    g=np.full(s.shape,cv2.GC_BGD,np.uint8); g[cv2.dilate(s,E(13))>0]=cv2.GC_PR_BGD; g[s>0]=cv2.GC_PR_FGD; g[cv2.erode(s,E(13))>0]=cv2.GC_FGD
    f=np.dstack([L[...,0]*2,128+4*L[...,1],128+4*L[...,2]]).clip(0,255).astype(np.uint8); g[(cv2.erode((dk&(s==0)).astype(np.uint8),E(3))>0)]=cv2.GC_BGD
    for p in FG.get(i,[]): z_=np.zeros_like(s); cv2.fillPoly(z_,[np.int32(p)],1); g[cv2.erode(z_,E(5))>0]=cv2.GC_FGD
    for p in BG.get(i,[]): cv2.fillPoly(g,[np.int32(p)],cv2.GC_BGD)
    cv2.grabCut(np.ascontiguousarray(f),g,None,np.zeros((1,65)),np.zeros((1,65)),4,cv2.GC_INIT_WITH_MASK); m=((g==1)|(g==3)).astype(np.uint8); m=cv2.morphologyEx(cv2.morphologyEx(m,cv2.MORPH_CLOSE,E(5)),cv2.MORPH_OPEN,E(5)); n,lb,st,_=cv2.connectedComponentsWithStats(m); m=np.isin(lb,[z for z in range(1,n) if st[z,4]>.01*st[1:,4].max()]).astype(np.uint8)
    if i=='bus':      # the beads are part of the toy; the sliver of floor behind the last window is not
        for z in range(1,(r:=cv2.connectedComponentsWithStats(1-m))[0]):
            if r[2][z,4]<.02*N*N and r[2][z,0]<.52*N: m[r[1]==z]=1
    if i=='bunny-striped': cv2.fillPoly(m,[np.int32([(335,815),(329,835),(323,855),(318,868),(352,868),(352,815)])],0)
    if i.startswith('bunny'):      # slivers of backdrop between the arms and the body
        r=((ch<5.5)&(q[...,0]<b[0]+9)&(q[...,0]>12)).astype(np.uint8)&m; r[int(.80*N):]=0; r[:int(.44*N)]=0; r=cv2.morphologyEx(r,cv2.MORPH_OPEN,E(3)); n,lb,st,_=cv2.connectedComponentsWithStats(r)
        for z in range(1,n):
            if st[z,4]>14: m[cv2.dilate((lb==z).astype(np.uint8),E(5))>0]=0
        m=cv2.morphologyEx(m,cv2.MORPH_OPEN,E(5))
    m=(cv2.GaussianBlur(cv2.erode(m,E(3)).astype(np.float32),(0,0),4.2 if i.startswith('bunny') else 1.8)>.5).astype(np.uint8); a=cv2.GaussianBlur(m.astype(np.float32),(0,0),.9); P=near(P,cv2.erode(m,E(5))>0); P=hue(i,P)
    sr=np.clip((l/F)@np.array([.2126,.7152,.0722]),.05,1.).astype(np.float32); o_=cv2.dilate(m,E(9))==0; sr=near(sr[...,None],o_)[...,0]; sr=cv2.GaussianBlur(sr,(0,0),2.); sr[sr>.985]=1      # the shot's own shadow
    np.savez_compressed(W+f'cut/{i}.npz',S=sr,P=P.astype(np.float32),a=a); ys,xs=np.nonzero(m); print(i,N,'bbox',xs.min(),ys.min(),xs.max(),ys.max(),'share',round(m.mean(),3),flush=True)
    o=np.float32([70,70,200])/255; v=(to_srgb(P)*a[...,None]+o*(1-a[...,None]))[...,::-1]*255; cv2.imwrite(W+f'v/cut-{i}.png',v.clip(0,255).astype(np.uint8))
if __name__=='__main__':
    for i in sys.argv[1:] or SRC: cut(i)
    q=[cv2.resize(cv2.imread(W+f'v/cut-{i}.png'),(800,800),interpolation=cv2.INTER_AREA) for i in SRC]; q.append(q[0]*0); cv2.imwrite(W+'v/cuts.jpg',np.vstack([np.hstack(q[:3]),np.hstack(q[3:])]))
