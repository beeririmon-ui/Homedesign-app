"""gate85.py: the colour gate, part two. The median hides a lit side that is too light: here the 85th percentile of lightness of the still is set beside that of the SKU photo (the same crop of cloth, clay or wood that the median is read from)."""
import os,sys,json,re; S=os.environ.get('W_STILLS30','/tmp/claude-0/s/413234451779/scratchpad/stills').rstrip('/')+'/'; sys.path.insert(0,S)
import numpy as np,cv2
from lmap import M
LIM=10.; L=json.load(open(S+'looks.json')); src=open(S+'crops.py').read(); BOX={k.strip():v for k,v in eval(src[src.index('B={')+2:src.index('}',src.index('B={'))+1]).items() if not k.endswith(' ')}
nm=lambda u:re.sub(r'[^A-Za-z0-9._-]','_',u.split('?')[0].split('/')[-1])[-90:]; lab=lambda im:cv2.cvtColor(im.astype(np.float32)/255,cv2.COLOR_BGR2LAB); by={}
for k,i in M.items(): by.setdefault(i,k)
def sku(i):
    u=L[by[i]]['image']; im=cv2.imread(S+'sup/'+nm(u)) if u else None
    if im is None: return None,'no photo'
    if max(im.shape[:2])>1000: z=1000/max(im.shape[:2]); im=cv2.resize(im,None,fx=z,fy=z,interpolation=cv2.INTER_AREA)
    p=lab(im); h,w=p.shape[:2]
    if i in BOX: b=[float(x) for x in BOX[i].split(',')]; q=p[int(b[1]*h):int(b[3]*h),int(b[0]*w):int(b[2]*w)].reshape(-1,3); return np.percentile(q[:,0],[50,85]),'crop'
    wh=(p[...,0]>93)&(np.hypot(p[...,1],p[...,2])<6)
    if wh.mean()<.3: return None,'scene photo without a crop'
    e=cv2.erode((~wh).astype(np.uint8),np.ones((5,5),np.uint8))>0; return np.percentile(p[e][:,0],[50,85]),'product on white'
def ours(i): im=lab(cv2.imread(S+f'out/{i}.png')); m=cv2.erode((cv2.imread(S+f'out/{i}-mask.png',0)>127).astype(np.uint8),np.ones((7,7),np.uint8))>0; return np.percentile(im[m][:,0],[50,85])
def run(i):
    a=ours(i); s,w=sku(i)
    if s is None: return dict(ours=round(float(a[1]),1),against=w)
    d=float(a[1]-s[1]); return dict(ours=round(float(a[1]),1),sku=round(float(s[1]),1),dL85=round(d,1),dL50=round(float(a[0]-s[0]),1),against=w,flag=bool(abs(d)>LIM))
if __name__=='__main__':
    for i in sys.argv[1:] or sorted(by):
        r=run(i)
        if sys.argv[1:] or r.get('flag'): print(i,r)
