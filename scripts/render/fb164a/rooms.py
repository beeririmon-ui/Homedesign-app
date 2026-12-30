"""rooms.py prep [ids]: for every room picture: our frame without the default, with our clay at the card's size and place in it (0 calls) -> work/<job>-in.png
rooms.py go <ids> [live] [tN]: the edit (nano-banana-2, 2K, 16:9). Image 1 is our crop with the clay, image 2 our own studio still. No supplier picture."""
import sys; from gen import *
import cv2,numpy as np; from cam import *; from base import F,base,tableset
q=lambda *a:np.float32(a)
def im8(p,f=1): return cv2.imread(p,f)
def warp(dst,tex,quad,sh=1.,sm=4):
    """a flat picture on a plane quad of the frame"""
    h,w=tex.shape[:2]; M=cv2.getPerspectiveTransform(q((0,0),(w,0),(w,h),(0,h)),np.float32(quad)*1); t=cv2.warpPerspective(tex,M,(WD,H),flags=cv2.INTER_AREA); m=cv2.warpPerspective(np.full((h,w),255,np.uint8),M,(WD,H)); a=m[...,None]/255.; dst[:]=np.uint8(dst*(1-a)+np.clip(t*sh,0,255)*a); return m>0
def paste(dst,spr,x,y,w=None,h=None,flip=False,gain=1.):
    """cut-out of our still: its box w or h px, foot centre at x,y"""
    a=spr[...,3]; ys,xs=np.nonzero(a>40); s=spr[ys.min():ys.max()+1,xs.min():xs.max()+1]; s=s[:,::-1] if flip else s
    W_=w or s.shape[1]*h/s.shape[0]; H_=h or s.shape[0]*w/s.shape[1]; M=q((W_/s.shape[1],0,x-W_/2),(0,H_/s.shape[0],y-H_)); k=max(1,int(s.shape[1]/W_/2)); s=cv2.GaussianBlur(s,(0,0),.4*s.shape[1]/W_) if s.shape[1]>W_ else s
    p=s.astype(np.float32); al=p[...,3:]/255; p[...,:3]*=al; o=cv2.warpAffine(p,M,(WD,H),flags=cv2.INTER_LINEAR); A=o[...,3:]/255; dst[:]=np.uint8(np.clip(dst*(1-A)+o[...,:3]*gain,0,255)); return A[...,0]>.4
# ---- tablecloths
QD1={'modern-country':[(183,945),(515,1030),(1434,870),(1078,837)],'nordic':[(213,945),(545,1020),(1373,866),(1060,835)],'japandi':[(156,937),(529,1007),(1427,864),(1066,833)]}
CLOTH={'D-1':('sage',(222,231,238),(140,170,146)),'D-8':('linen',(205,216,226),(205,216,226))}
def tex(kind,w,h,along,trim):   # cm x 10 px; along: the axis of the table's length runs with x
    _,c0,c1=CLOTH[kind]; t=np.zeros((int(h*10),int(w*10),3),np.uint8); t[:]=c0
    if kind=='D-1':
        n=t.shape[1] if along else t.shape[0]
        for k in range(0,n,100): 
            if along: t[:,k:k+50]=c1
            else: t[k:k+50]=c1
    if trim and kind=='D-8': t[-35:]=(34,36,46)
    if trim and kind=='D-1': t[-80:]=np.uint8(t[-80:]*.93); t[-84:-80]=(110,130,115)
    return t
def cloth1(b,kind,style,f):
    m=np.zeros((H,WD),bool)
    if style=='warm-modern':
        L=[(342,945),(352,925),(400,905),(480,890),(600,875),(750,860),(900,848),(1050,840),(1180,838),(1270,845),(1318,860),(1322,876),(1290,898),(1200,920),(1050,945),(900,965),(750,980),(600,988),(480,985),(390,972)]
        lo=[(342,945),(390,972),(480,985),(600,988),(750,980),(900,965),(1050,945),(1200,920),(1290,898),(1322,876)]; dr=[250,285,262,245,232,215,195,178,185,165]
        P=np.int32(lo+[(x,y+d) for (x,y),d in zip(lo[::-1],dr[::-1])]); z=cv2.fillPoly(np.zeros((H,WD),np.uint8),[P],1)>0; b[z]=np.uint8(np.array(CLOTH[kind][1])*.86); t=np.int32([(x,y+d) for (x,y),d in zip(lo,dr)]); cv2.polylines(b,[t-np.int32([0,9])],False,(34,36,46),20); z2=cv2.fillPoly(np.zeros((H,WD),np.uint8),[np.int32(L)],1)>0; b[z2]=CLOTH[kind][1]; m=z|z2
    else:
        BL,FL,FR,BR=[np.float32(p) for p in QD1[style]]; dn=lambda p,v:p+np.float32([0,v]); dF,dR,dB=278,160,235
        FL2=FL+np.float32([-2,0]); m|=warp(b,tex(kind,85,30,False,True),[BL,FL2,dn(FL2,dF*1.08),dn(BL,dB)],.72); m|=warp(b,tex(kind,160,27.5,True,True),[FL2,FR,dn(FR,dR),dn(FL2,dF)],.88)
        m|=warp(b,tex(kind,160,85,True,False),[BL,BR,FR,FL2],1.)
    pad=F.im(F.row(f,'bench-pad')['layer'])[...,3]>120; xs=np.nonzero(pad.any(0))[0]; top=np.array([np.nonzero(pad[:,x])[0].min() if pad[:,x].any() else H for x in range(WD)]); top[xs.min()-24:xs.min()]=top[xs.min()+4]+34; k=np.arange(H)[:,None]>=top[None]; return m&~k,k
QD2={'modern-country':([(0,908),(250,908),(250,918),(0,968)],205),'nordic':([(0,900),(75,909),(75,911),(0,924)],210),'japandi':([(0,888),(388,892),(388,900),(0,997)],205),'warm-modern':([(0,888),(120,884),(220,884),(282,891),(300,899),(282,914),(190,932),(100,950),(0,973)],185)}
def cloth2(b,kind,style,f):
    T,d=QD2[style]; T=np.float32(T); m=np.zeros((H,WD),bool); lo=[p for p in T[-(6 if style=='warm-modern' else 2):]][::-1]
    if style=='warm-modern': lo=[(0,973),(100,950),(190,932),(282,914),(300,899)]
    y0,yR=lo[0],lo[-1]; w=lo[-1][0]; dl=d*1.12
    P=np.int32([*lo,(lo[-1][0]+4,lo[-1][1]+d),(lo[0][0],lo[0][1]+dl)]); z=cv2.fillPoly(np.zeros((H,WD),np.uint8),[P],1)>0; c0,c1=CLOTH[kind][1:]; b[z]=np.uint8(np.array(c0)*.85)
    if kind=='D-1':
        x=w; 
        while x>0: cv2.fillPoly(b,[np.int32([(x,0),(x-38,0),(x-38,H),(x,H)])],0) if 0 else None; s=np.zeros((H,WD),bool); s[:,max(0,int(x-38)):int(x)]=1; b[s&z]=np.uint8(np.array(c1)*.85); x-=78
    e=np.int32([(lo[0][0],lo[0][1]+dl),(lo[-1][0]+4,lo[-1][1]+d)]); cv2.line(b,tuple(int(v) for v in e[0]-[0,10]),tuple(int(v) for v in e[1]-[0,10]),(34,36,46) if kind=='D-8' else (115,140,120),20)
    z2=cv2.fillPoly(np.zeros((H,WD),np.uint8),[np.int32(T)],1)>0; b[z2]=c0
    if kind=='D-1':
        for k in range(0,4): cv2.fillPoly(b,[np.int32([(250-k*78,908),(212-k*78,908),(int(212-k*78-20),918+k*18),(int(250-k*78-10),918+k*16)])],c1)
    return z|z2,np.zeros((H,WD),bool)
# ---- the jobs: frame, crop x y w (16:9), default slots left out
TB=('table-runner','centerpiece-vase','candle-holders','vase-sprig')
J={}
def job(k,f,item,crop,skip,draw,prompt,flipref=False): J[k]=dict(f=f,item=item,crop=crop,skip=skip,draw=draw,prompt=prompt)
KEEP=" Everything else in image 1 stays exactly the same: the same framing, camera, walls, floor, furniture, light and colours, pixel for pixel. No new objects. Photorealistic interior photograph, no text."
CL={'D-1':"the washed cotton-linen tablecloth of image 2: bold even stripes of muted sage green and warm off-white, each stripe 5 cm wide, and a softly gathered 8 cm ruffle of the same cloth along every hem. The stripes run across the width of the table; on the long side they hang down vertically, on the short end they lie horizontally",
    'D-8':"the tablecloth of image 2: plain light oatmeal linen-look cloth with fine slubs, and along every hem one narrow very dark brown-black trim with a short dense cut fringe, 3.5 cm in all"}
def cprompt(kind,extra=''): return ("Image 1 is a photograph of a dining room; a flat computer mock-up of a tablecloth is drawn on the dining table. Image 2 shows the real product, folded. Replace the mock-up in image 1 by the real thing: "+CL[kind]+". The cloth lies flat and smooth on the whole table top and hangs straight down over the edges to exactly the height where the mock-up ends, 28 cm below the table top, with a few soft natural folds at the corners; it does not reach the floor or the seats. The table legs below the hem, the chairs behind and the bench in front stay visible as they are; the bench and its seat pad stand in front of the cloth. The table top is EMPTY: only the cloth, no vase, no plates, no candles."+extra+" Lit exactly like the room, with the same exposure, contrast and white balance as the table and chairs around it, and a soft shadow under the cloth."+KEEP)
for s in('modern-country','nordic','warm-modern','japandi'):
    kd='D-1' if s=='modern-country' else 'D-8'
    job(f'{kd}-D1-{s}',f'dining.{s}',kd,(0,640,1520),tableset(f'dining.{s}'),lambda b,s=s,kd=kd,f=f'dining.{s}':cloth1(b,kd,s,f),cprompt(kd))
    job(f'{kd}-D2-{s}',f'dining-d2.{s}',kd,(0,600,960),('table-runner','bowl') if s=='modern-country' else ('table-runner',),lambda b,s=s,kd=kd,f=f'dining-d2.{s}':cloth2(b,kd,s,f),cprompt(kd," Only one end of the table is in the picture, at the left edge."))
def small(b,f,item,x,y,**k): return paste(b,im8(W+f'work/cut-{item}.png',-1),x,y,**k),np.zeros((H,WD),bool)
SM="Image 1 is a photograph of a room; a rough cut-out of a product is stuck into it as a mock-up. Image 2 shows the real product. Replace the mock-up by the real product, photographed in this room: "
SAME=" Exactly the same position, the same size and the same outline height and width as the mock-up."
c=D1(661.3)
job('D-2-D1-modern-country','dining.modern-country','D-2',(800,200,960),(),lambda b:small(b,0,'D-2',1284,548,h=125,flip=True),SM+"the pale honey willow wall basket, round and full with a scalloped ribbed weave, thick twisted rim and one arched twisted handle, 31 cm wide and 38 cm high, EMPTY: no lining, no flowers. It hangs on the right-hand wall, the wall of the kitchen shelf, from its handle on one small nail; its back is flat against that wall, which runs away from us to the left, so the basket is seen a little from its right side."+SAME+" Warm lamp light from the right as on the shelf, soft shadow on the wall to its left and below."+KEEP)
job('D-7-D2-japandi','dining-d2.japandi','D-7',(1080,330,960),(),lambda b:small(b,0,'D-7',1540,733,h=89),SM+"the small matt black stoneware teapot with one brush stroke of olive-gold glaze, a flat black lid and a tall arched bamboo cane handle, 17 cm wide and 21 cm high. It stands firmly on the stone counter, seen almost at eye level, only very slightly from above."+SAME+" Lit by the warm light strip from above and behind like the bowl and the mills beside it, dark room, soft contact shadow on the counter."+KEEP)
job('L-4-M0-japandi','living-room.japandi','L-4',(760,900,960),('candle-holders',),lambda b:small(b,0,'L-4',1236,1264,h=68),SM+"the small coarse stoneware aroma burner: a squat dark slate grey base with a rusty brown upper band and a window with a little empty clay cup inside, and on it a loose dark square dish with four corners curling up, 14 cm across and 11 cm high. Unlit and EMPTY, no candle, no flame. It stands on the flat dark wooden tray on the coffee table."+SAME+" Evening room: dim warm lamp light from the right, soft contact shadow on the tray."+KEEP)
def tray(b,f,X,Y,cam,hy,y0=None):
    C_=cam(hy); r=.175; t=np.linspace(0,2*np.pi,90,endpoint=False); top=[C_.P(X+r*np.cos(a),Y+r*np.sin(a),.9+.06)[:2] for a in t]; bot=[C_.P(X+(r-.004)*np.cos(a),Y+(r-.004)*np.sin(a),.9)[:2] for a in t]; o=np.float32([0,(y0-max(p[1] for p in bot)) if y0 else 0]); top,bot=np.float32(top)+o,np.float32(bot)+o
    hu=cv2.convexHull(np.float32([*top,*bot]))[:,0]; z=cv2.fillPoly(np.zeros((H,WD),np.uint8),[np.int32(np.round(hu*16))],1,shift=4)>0; b[z]=(66,120,165); cv2.fillPoly(b,[np.int32(np.round(top*16))],(50,88,120),shift=4); cv2.polylines(b,[np.int32(np.round(top*16))],True,(95,155,200),2,cv2.LINE_AA,4); print('  tray px',np.ptp(hu[:,0]).round(),np.ptp(hu[:,1]).round(),'x',hu[:,0].min().round(),hu[:,0].max().round(),'y',hu[:,1].max().round()); return z,np.zeros((H,WD),bool)
TR="Image 1 is a photograph of a kitchen; a flat computer mock-up of a low round tray stands on the counter. Image 2 shows the real product from above. Replace the mock-up by the real product: the low round woven rattan basket tray in warm honey brown, 35 cm across and 6 cm high, straight woven walls, wrapped rim, a low hand hole on its left and its right side, EMPTY. The camera is almost at the height of the counter, so we see the front wall of the tray and only a very thin sliver of its inside above the front rim, exactly as the mock-up shows."+SAME+" It stands flat on the counter with a soft contact shadow, lit like the things beside it."+KEEP
for s,fr,cm,hy,X,Y,y0,cr in(('boho','dining',D1,661.3,7.03,3.52,774,(1760,420,960)),('boho','dining-d2',D2,663,7.03,3.55,762,(970,420,960)),('mediterranean','dining',D1,666.4,7.03,3.56,781,(1760,420,960)),('mediterranean','dining-d2',D2,756.5,7.03,3.5,845,(900,500,960))):
    job(f"D-10-{'D1' if fr=='dining' else 'D2'}-{s}",f'{fr}.{s}','D-10',cr,('bowl',),lambda b,X=X,Y=Y,cm=cm,hy=hy,y0=y0:tray(b,0,X,Y,cm,hy,y0),TR)
PXC=5.85
def bol(b,f,x,y):
    w,h=51*PXC,20*PXC; r=4*PXC; z=np.zeros((H,WD),np.uint8); L=np.zeros((int(h),int(w-2*r),3),np.uint8); L[:]=(215,226,233)
    for k in range(0,L.shape[1],6): L[:,k:k+3]=(80,117,156)
    L=np.uint8(L*np.interp(np.arange(L.shape[0])/L.shape[0],[0,.3,1],[.95,1,.55])[:,None,None]); x0,y0=int(x-w/2+r),int(y-h); b[y0:y0+L.shape[0],x0:x0+L.shape[1]]=L; z[y0:y0+L.shape[0],x0:x0+L.shape[1]]=1
    for s in(-1,1):
        cx=int(x+s*(w/2-r*.7)); cv2.ellipse(b,(cx,int(y-h/2)),(int(r*.9),int(h/2+3.0*PXC)),0,0,360,(135,165,190),-1,cv2.LINE_AA); cv2.ellipse(z,(cx,int(y-h/2)),(int(r*.9),int(h/2+3*PXC)),0,0,360,1,-1)
    return z>0,np.zeros((H,WD),bool)
BD=" It rests on the bed cover, leaning lightly against the pillows, its weight pressed a little into the cloth, with a soft contact shadow under it. Lit by the window from the left like the pillows. The pillows behind it, the headboard and the bedding are complete and clean."
for s,x,y in(('modern-country',1360,1012),('boho',1370,1004)):
    job(f'B-1-MB0-{s}',f'master.{s}','B-1',(720,560,1280),('cushions',),lambda b,x=x,y=y:bol(b,0,x,y),"Image 1 is a photograph of a bedroom; a flat computer mock-up of a bolster cushion lies on the bed. Image 2 shows the real product. Replace the mock-up by the real product: one round firm bolster cushion, a cylinder 51 cm long and 20 cm thick, lying crosswise with its long side to us, fine even stripes of warm mid brown and cream running around it, so on this side they are upright, and at each end a softly gathered ruffle of the same striped cloth standing out around the end."+SAME+BD+KEEP)
for s,x,y in(('modern-country',1360,1022),('warm-modern',1360,932),('mediterranean',1378,1040)):
    job(f'B-4-MB0-{s}',f'master.{s}','B-4',(720,480 if s=='warm-modern' else 560,1280),('cushions',),lambda b,x=x,y=y:small(b,0,'B-4',x,y,w=90*PXC,h=35*PXC+8),SM+"one very long low lumbar cushion, 90 cm wide and 35 cm high, two and a half times as wide as high, in heavy woven chenille with a fine grainy herringbone structure, muted sage green, plain knife edges, pointed corners, a soft dent in the middle of the top edge. It stands on its long edge in front of the pillows, in the middle of the bed."+SAME+BD+KEEP)
def valet(b,f,X,hy,zb=1.50):
    C_=MB1(hy); w=17.66; p=lambda x,y,z:np.float32(C_.P(x,y,z)[:2]); m=np.zeros((H,WD),np.uint8)
    def ln(a,c,t,col):
        for g,v in((b,col),(m,1)): cv2.line(g,tuple(int(round(u*16)) for u in a),tuple(int(round(u*16)) for u in c),v,t,cv2.LINE_AA if g is b else 8,4)
    s=1813/C_.P(X,w+.2,zb)[2]/100
    ln(p(X,w,zb),p(X,w+.215,zb),max(2,int(2.8*s)),(110,160,205)); e=p(X,w+.22,zb); cv2.circle(b,tuple(int(v) for v in e),int(1.4*s),(140,185,220),-1,cv2.LINE_AA)
    br=(70,140,180); y2=w+.225; ln(p(X,w+.01,zb+.18),p(X,y2,zb+.055),3,br); ln(p(X,y2,zb+.055),p(X,y2,zb-.025),3,br); ln(p(X,y2,zb-.025),p(X,y2-.03,zb-.025),3,br); ln(p(X,w+.005,zb+.195),p(X,w+.005,zb+.165),5,br); ys,xs=np.nonzero(m); print('  valet px',xs.min(),xs.max(),ys.min(),ys.max()); return m>0,np.zeros((H,WD),bool)
for s,X,hy,cr in(('nordic',.86,686.8,(1560,140,960)),('warm-modern',.92,640.9,(1640,90,960))):
    job(f'B-3-MB1-{s}',f'master-mb1.{s}','B-3',cr,(),lambda b,X=X,hy=hy:valet(b,0,X,hy),"Image 1 is a photograph of a bedroom; a small simple computer mock-up of a wall valet hanger is drawn on the wall in the middle of the picture. Image 2 shows the real product. Replace the mock-up by the real product, photographed on this wall: one round pale beech bar, 22 cm long and 2.8 cm thick, sticking straight out from the wall towards us, and one single thin brushed brass rod that runs from a small tab on the wall above, slanting down to the front end of the bar, down in front of the round end of the bar and a little back under it. EMPTY: no clothes, no hanger."+SAME+" It is small and slim. Same light as the wall around it, and one soft thin shadow on the wall."+KEEP)
def crop(b,c): x,y,w=c; h=round(w*9/16); return b[y:y+h,x:x+w]
def ghosts(f,b,skip,m):
    """what the default layers were cut over (the old vase in the plate) is painted out in the input"""
    g=np.zeros((H,WD),np.uint8)
    for s in skip:
        r=F.row(f,s)
        if r and r['layer']: g|=(F.im(r['layer'])[...,3]>0).astype(np.uint8)
    g=cv2.dilate(g,np.ones((7,7),np.uint8)); g[m]=0; return cv2.inpaint(b,g,7,cv2.INPAINT_TELEA) if f in('dining.modern-country','dining.nordic','dining-d2.modern-country') and g.any() else b
def prep(k):
    j=J[k]; b0=np.uint8(np.clip(base(j['f'],j['skip'],k+'-base'),0,255).round()); b=b0.copy(); m,keep=j['draw'](b); b[keep]=b0[keep]; b=ghosts(j['f'],b,j['skip'],m); cv2.imwrite(W+f'work/{k}-clay.png',np.uint8(m)*255); cv2.imwrite(W+f'work/{k}-in.png',cv2.resize(crop(b,j['crop']),(1376*2,774*2),interpolation=cv2.INTER_CUBIC)); return b
if __name__=='__main__':
    a=sys.argv[1:]; ids=[k for k in J if any(k.startswith(x) for x in a[1:] if x not in('live',) and not (x[0]=='t' and x[1:].isdigit()))] if len(a)>1 and [x for x in a[1:] if x!='live'] else list(J); n=next((int(x[1:]) for x in a if x[0]=='t' and x[1:].isdigit()),1)
    if a[0]=='prep':
        for k in ids: print(k); prep(k)
    if a[0]=='go':
        from st1 import CARD
        def ref(i):
            p=W+f'work/ref-{i}.png'
            import os
            if not os.path.exists(p): c=im8(W+f'work/cut-{i}.png',-1); A=c[...,3:]/255.; cv2.imwrite(p,np.uint8(c[...,:3]*A+np.array([219,231,240])*(1-A)))
            return p
        many([((k+('' if n==1 else f'-t{n}'),J[k]['prompt']),dict(size='2K',ar='16:9',inp=(W+f'work/{k}-in.png',ref(J[k]['item'])),note=f"room picture {J[k]['f']} {CARD[J[k]['item']]['card_id']}",extra=dict(card=CARD[J[k]['item']]['card_id'],frame=J[k]['f'],crop=J[k]['crop']))) for k in ids],'live' in a)
