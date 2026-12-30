"""place.py ($0): the toys into the rooms. Scale from the room's own perspective: px per cm at a point of a plane = (y - horizon) / D, D = how far (cm) the camera is over the plane.
Desks: D solved from the four corners of the desk top in the plate (90 x 50 cm). Beds: D 42 (pillow foot 74 cm long and the depth of the room file agree within 5%)."""
import sys,os; sys.path[:0]=['/home/user/homedesign-app/scripts/render','/home/user/homedesign-app/scripts/render/stills30']
import cv2,numpy as np, fb158_lib as F, fb148_edge as ED
from flat import to_srgb,to_lin
W=os.environ.get('W163','/tmp/claude-0/s/413234451779/scratchpad/fb163b/'); WD,H=2720,1530; FPX=24/36*WD
BUS,DR,ST,LION='toy-cars-aliexpress-beech-bus-dark-wheels-10','soft-toy-aliexpress-linen-bunny-dress-35','soft-toy-aliexpress-linen-bunny-striped-35','soft-toy-aliexpress-crochet-lion-26'
# raw px per cm and the anchor (the ground point under the middle) on the 1024 shot
OBJ={'bus':(66.,(455,712)),'bunny-dress':(29.4,(500,872)),'bunny-striped':(29.4,(505,872)),'lion':(37.7,(500,862)),'monkey':(39.,(520,835))}
# desk corners: left front, right front, left back (or None), on the 2720 canvas
DESK={'boy.warm-modern':((1697,898),(2416,941),None),'boy.boho':((1706,904),(2487,963),(1810,868)),'boy.modern-country':((1726,933),(2416,996),(1801,895)),'boy.japandi':((1710,913),(2476,990),(1804,874)),'girl.nordic':((1707,893),(2505,940),None)}
P={'bus.boy.warm-modern':dict(o='bus',f='boy.warm-modern',slot='toy-cars',card=BUS,at=(1915,892),gain=.93,soft=.6,z=46.005),
'bus.boy.boho':dict(o='bus',f='boy.boho',slot='toy-cars',card=BUS,at=(1950,907),gain=1.0,soft=.95),
'bus.boy.modern-country':dict(o='bus',f='boy.modern-country',slot='toy-cars',card=BUS,at=(1806,914),gain=1.0,soft=.42),
'bus.boy.japandi':dict(o='bus',f='boy.japandi',slot='toy-cars',card=BUS,at=(1968,900),gain=1.03,soft=.55),
'bus.girl.nordic':dict(o='bus',f='girl.nordic',slot='toys',card=BUS,at=(1960,899),gain=1.06,soft=.8),
'dress.girl.mediterranean':dict(o='bunny-dress',f='girl.mediterranean',slot='soft-toy',card=DR,at=(700,987),gain=1.02,soft=.65,legs=1.2,tint=(1.04,1.,.93),bed=1),
'striped.boy.mediterranean':dict(o='bunny-striped',f='boy.mediterranean',slot='soft-toy',card=ST,at=(650,957),gain=.98,soft=.65,legs=1.2,tint=(1.04,1.,.92),bed=1),
'lion.boy.boho':dict(o='lion',f='boy.boho',slot='soft-toy',card=LION,at=(684,968),gain=1.0,soft=.5,bed=1),
'monkey.girl.boho':dict(o='monkey',f='girl.boho',slot='soft-toy',card=LION,at=(694,991),gain=1.0,soft=.6,bed=1)}
def D(f,bed):
    if bed: return 42.,{}
    h=F.horizon(f)[0]; q=[((x-.52*WD)/(y-h),FPX/(y-h)) for x,y in(p for p in DESK[f] if p)]; a=90/np.hypot(q[0][0]-q[1][0],q[0][1]-q[1][1]); b=50/np.hypot(q[0][0]-q[2][0],q[0][1]-q[2][1]) if len(q)>2 else None
    return (a+b)/2 if b else a,dict(from_length_90=round(a,1),from_depth_50=b and round(b,1))
from grey import shadow as studio_shadow
def build(k):
    q=P[k]; ppo,(ax,ay)=OBJ[q['o']]; h,src=F.horizon(q['f']); d,how=D(q['f'],q.get('bed')); x,y=q['at']; ppc=(y-h)/d; s=ppc/ppo; Z=np.load(W+f"cut/{q['o']}.npz"); C,a=Z['P'].astype(np.float32),Z['a']
    SS=4; x0,y0=int(x-ax*s-60),int(y-ay*s-60); w=int(1024*s+130); M=np.float32([[s*SS,0,(x-ax*s-x0)*SS],[0,s*SS,(y-ay*s-y0)*SS]]); z=(w*SS,w*SS)
    pre=lambda v:cv2.GaussianBlur(v,(0,0),max(.01,.35/(s*SS))) if s*SS<1 else v
    A=cv2.warpAffine(pre(a),M,z,flags=cv2.INTER_LINEAR); X=cv2.warpAffine(pre(C*a[...,None]),M,z,flags=cv2.INTER_LINEAR); r=lambda v:cv2.GaussianBlur(cv2.resize(v,(w,w),interpolation=cv2.INTER_AREA),(0,0),q.get('soft',.5)); A,X=r(A),r(X); X=X/np.maximum(A,1e-4)[...,None]
    X=X*q['gain']*np.float32(q.get('tint',(1,1,1)))
    if q.get('legs'):      # the shot's key fell off towards the feet: the bed is lit evenly
        yy=np.mgrid[0:w,0:w][0]+y0; t=np.clip((yy-(y-(ay-770)*s))/(110*s),0,1)[...,None]; X=X*(1+(q['legs']-1)*t)*np.float32([1,1-.0*1,1])*(1+t*np.float32([.03,0,-.05]))
    rgb=to_srgb(X.clip(0,1))
    # shadow: thrown on the surface to the right, away from the window; the contact is the darkest
    big=np.zeros((1400,1400),np.float32); big[100:1124,100:1124]=a; S=studio_shadow(big>.5,st=q.get('sh',1.5)).astype(np.float32); Ms=np.float32([[s,0,x-ax*s-x0-100*s],[0,s,y-ay*s-y0-100*s]]); S=cv2.warpAffine(cv2.GaussianBlur(S,(0,0),.4/s),Ms,(w,w),flags=cv2.INTER_AREA,borderValue=1.)
    if not q.get('bed'):      # under the body, between the wheels, and the soles of the wheels
        u=np.zeros((1024,1024),np.float32); cv2.fillPoly(u,[np.int32([(190,672),(470,712),(800,722),(850,700),(800,668),(300,640)])],1.); sole=np.zeros_like(u); cv2.ellipse(sole,((243,694),(105,16),4),1,-1); cv2.ellipse(sole,((585,729),(110,16),4),1,-1); Mu=np.float32([[s,0,x-ax*s-x0+.25*ppc],[0,s,y-ay*s-y0+.05*ppc]])
        rs=np.ones((1400,1400),np.float32); rs[100:1124,100:1124]=Z['S']; yy_,xx_=np.mgrid[0:1400,0:1400]-100; rs=1-(1-rs)*q.get('raws',.72)*np.clip((xx_-190)/60,0,1)*np.clip(np.minimum(np.minimum(xx_,1023-xx_),1023-yy_)/90,0,1)*np.clip((yy_-560)/80,0,1); S=np.minimum(S,cv2.warpAffine(cv2.GaussianBlur(rs,(0,0),.4/s),Ms,(w,w),flags=cv2.INTER_AREA,borderValue=1.))
        S=S*(1-.25*cv2.warpAffine(cv2.GaussianBlur(u,(0,0),14),Mu,(w,w),flags=cv2.INTER_AREA))*(1-.5*cv2.warpAffine(cv2.GaussianBlur(sole,(0,0),7),Mu,(w,w),flags=cv2.INTER_AREA))
    if q.get('bed'):      # and on the pillow behind it: near, soft, to the right
        for dx,dy,b,kk in((.35*ppc,.25*ppc,.35*ppc,.24),(1.1*ppc,.6*ppc,.9*ppc,.20)): S=S*(1-kk*cv2.GaussianBlur(cv2.warpAffine(A,np.float32([[1,0,dx],[0,1,dy]]),(w,w)),(0,0),b))
    if q.get('sclip'): xx,yy=np.meshgrid(np.arange(w)+x0,np.arange(w)+y0); c=np.zeros((H,WD),np.uint8); cv2.fillPoly(c,[np.int32(q['sclip'])],255); c=cv2.GaussianBlur(c.astype(np.float32)/255,(0,0),1.2)[y0:y0+w,x0:x0+w]; S=1-(1-S)*c
    S=1-.46*np.tanh((1-S)/.46)      # never darker than the house limit
    L=np.zeros((H,WD,4),np.uint8); L[y0:y0+w,x0:x0+w]=np.dstack([rgb[...,::-1]*255,A*255]).round().clip(0,255); L[L[...,3]<3]=0; O=np.full((H,WD),255,np.uint8); O[y0:y0+w,x0:x0+w]=(S*255).round().clip(0,255); O[O>252]=255
    ys,xs=np.nonzero(L[...,3]>127); q.update(ppc=round(ppc,2),D=round(d,1),how=how,hor=round(h,1),bbox=[int(xs.min()),int(ys.min()),int(xs.max())+1,int(ys.max())+1],s=round(s,4))
    return L,O
def comp(k,L,O): q=P[k]; return F.picture(q['f'],swap={q['slot']:(L,O)}) if F.row(q['f'],q['slot']) else F.over(F.picture(q['f']),L,O)
if __name__=='__main__':
    for k in [a for a in sys.argv[1:]] or P:
        L,O=build(k); q=P[k]; cv2.imwrite(W+f'room/{k}-L.png',L); cv2.imwrite(W+f'room/{k}-S.png',O); im=comp(k,L,O); cv2.imwrite(W+f'room/{k}-frame.png',im.round().astype(np.uint8)); b=q['bbox']; print(k,'ppc',q['ppc'],'D',q['D'],q['how'],'bbox',b,'cm',round((b[2]-b[0])/q['ppc'],1),round((b[3]-b[1])/q['ppc'],1),'jag',ED.jag(L),flush=True)
