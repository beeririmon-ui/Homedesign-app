"""gate85.py: the colour gate, part two. The median hides a lit side that is too light: here the 85th percentile of lightness of the still is set beside that of the SKU photo (the same crop of cloth, clay or wood that the median is read from, or the product area cut from an even backdrop; a photo where neither is possible is skipped)."""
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
    # no crop: the product alone, or nothing. The backdrop is the colour of the photo's border; text, rulers and small print fall out by size
    bd=np.concatenate([p[:6].reshape(-1,3),p[-6:].reshape(-1,3),p[:,:6].reshape(-1,3),p[:,-6:].reshape(-1,3)]); bg=np.median(bd,0)
    if np.mean(np.linalg.norm(bd-bg,axis=1)<6)<.85: return None,'skipped: no even backdrop in the photo'
    f=(np.linalg.norm(cv2.GaussianBlur(p,(0,0),1.)-bg,axis=2)>9).astype(np.uint8); k=max(7,int(.016*max(h,w))|1); f=cv2.morphologyEx(cv2.morphologyEx(f,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)),cv2.MORPH_OPEN,np.ones((k,k),np.uint8)); n,l,st,_=cv2.connectedComponentsWithStats(f)
    if n<2: return None,'skipped: product not found'
    z=1+int(np.argmax(st[1:,4])); x,y,ww,hh,ar=st[z]; g=l==z; hu=np.zeros_like(f); c,_=cv2.findContours(g.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cv2.drawContours(hu,c,-1,1,-1); side=(x<=1)+(y<=1)+(x+ww>=w-1)+(y+hh>=h-1)
    if ar<.03*h*w or side>1 or g.sum()<.8*hu.sum(): return None,'skipped: product not cleanly separable'
    q=p[cv2.erode(g.astype(np.uint8),np.ones((7,7),np.uint8))>0]
    if len(q)<1500 or np.mean(np.linalg.norm(q-bg,axis=1)<9)>.12: return None,'skipped: backdrop inside the product area'
    return np.percentile(q[:,0],[50,85]),'product area'
def ours(i): im=lab(cv2.imread(S+f'out/{i}.png')); m=cv2.erode((cv2.imread(S+f'out/{i}-mask.png',0)>127).astype(np.uint8),np.ones((7,7),np.uint8))>0; return np.percentile(im[m][:,0],[50,85])
def run(i):
    a=ours(i); s,w=sku(i)
    if s is None: return dict(ours=round(float(a[1]),1),against=w)
    d=float(a[1]-s[1]); return dict(ours=round(float(a[1]),1),sku=round(float(s[1]),1),dL85=round(d,1),dL50=round(float(a[0]-s[0]),1),against=w,flag=bool(abs(d)>LIM))
if __name__=='__main__':
    for i in sys.argv[1:] or sorted(by):
        r=run(i)
        if sys.argv[1:] or r.get('flag'): print(i,r)
