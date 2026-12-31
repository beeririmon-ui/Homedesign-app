"""colour.py: dE00 of a still's parts against the same parts of the SKU photo (boxes by eye, median of the middle half of L*), raw and
exposure-matched (one gain). The photos stay in the scratch; only numbers are written."""
import os,sys,json
R=os.path.abspath(os.path.join(os.path.dirname(__file__),'../../..'));sys.path.insert(0,R+'/assets/renders/wheel-studio/warm-modern/tools')
import numpy as np,cv2
from common import de00,to_lin,to_srgb
W=os.environ.get('W70','/tmp/claude-0/s/413234451779/scratchpad/stills70/')
# part: photo, photo box, still box (0-1), selection on L*
B={'avocado-lumbar':{'linen':('av-0',(.2,.35,.8,.65),(.22,.36,.78,.64),'all')},
 'jute-band':{'camel band':('ju-0',(.46,.3,.6,.75),(.52,.27,.6,.72),'all'),'cream panel':('ju-0',(.32,.3,.43,.75),(.40,.28,.46,.72),'all')},
 'globe-lamp':{'wood cap':('gl-6',(.56,.345,.71,.45),(.29,.31,.47,.43),'all'),'bamboo strips':('gl-6',(.47,.53,.79,.77),(.18,.52,.58,.78),'dark')},
 'beam-lamp':{'wood cap':('be-1',(.47,.53,.56,.6),(.405,.46,.5,.53),'all'),'wood plate':('be-1',(.73,.32,.81,.41),(.58,.3,.7,.35),'all'),'bamboo at the side':('be-1',(.34,.66,.4,.84),(.275,.6,.33,.78),'dark')},
 'clay-low':{'body':('cl-6',(.42,.56,.6,.69),(.32,.52,.68,.74),'all')},
 'straw-plates':{'straw':('pl-0',(.24,.49,.4,.64),(.15,.44,.36,.74),'light'),'black':('pl-0',(.39,.35,.44,.46),(.385,.25,.45,.4),'black')}}
lab=lambda im:cv2.cvtColor(np.float32(im)/255,cv2.COLOR_BGR2LAB)
def med(im,b,s):
    h,w=im.shape[:2];L=lab(im)[int(b[1]*h):int(b[3]*h),int(b[0]*w):int(b[2]*w)].reshape(-1,3);l=L[:,0]
    if s=='dark': L=L[l<np.percentile(l,45)]
    if s=='light': L=L[(l>np.percentile(l,45))&(l<np.percentile(l,92))]
    if s=='black': L=L[l<35]
    l=L[:,0];a,c=np.percentile(l,[25,75]);return np.median(L[(l>=a)&(l<=c)],0)
f=lambda c:to_lin(cv2.cvtColor(np.float32(c)[None,None],cv2.COLOR_Lab2RGB)[0,0]);Y=np.array([.2126,.7152,.0722])
def run(k):
    o=cv2.imread(W+f'st/out/{k}.png');q={}
    for n,(p,a,b,s) in B[k].items():
        i=cv2.imread(W+f'sku/{p}.img');cs,co=med(i,a,s),med(o,b,s);g=float(f(co)@Y)/max(float(f(cs)@Y),1e-6);cm=cv2.cvtColor(np.float32(np.clip(to_srgb(f(cs)*g),0,1))[None,None],cv2.COLOR_RGB2Lab)[0,0]
        q[n]=dict(photo=p,sku_lab=[round(float(v),1) for v in cs],still_lab=[round(float(v),1) for v in co],de00=round(float(de00(co,cs)),2),de00_exposure_matched=round(float(de00(co,cm)),2))
    return q
if __name__=='__main__':
    Q={k:run(k) for k in B};json.dump(Q,open(W+'colour.json','w'),indent=1)
    for k,q in Q.items():
        for n,v in q.items(): print(k,'|',n,v)
