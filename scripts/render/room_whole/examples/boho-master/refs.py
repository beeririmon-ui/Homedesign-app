"""refs.py frame k out-prefix slots... : collage guide (old option layers on the emptied room) + reference tiles"""
import sys;sys.path.insert(0,'/home/user/homedesign-app/scripts/render/room_whole');sys.path.insert(0,'.')
from rw import *;import json
R='/home/user/homedesign-app/';M={'mb0':json.load(open(R+'site/tools/tour/fb148/master.boho.manifest.json')),'mb1':json.load(open(R+'site/tools/tour/fb148/master-mb1.boho.manifest.json'))}
STILL={'vase-cj-textured-white-stoneware':'assets/renders/wheel-studio/warm-modern/living-room/vase/vase-cj-textured-white-stoneware.png','sofa-cover-cj-cotton-muslin-fringe-clay':'assets/renders/wheel-studio/warm-modern/master/throw/sofa-cover-cj-cotton-muslin-fringe-clay-150x200.png','bedding-cj-washed-linen-natural-set-natural-linen':'assets/renders/wheel-studio/warm-modern/master/bedding/bedding-cj-washed-linen-natural-set-natural-linen-1-8m.png','wall-decor-cj-water-hyacinth-round-38':'assets/renders/fb148-2026-12-25/stills/still-new-studio-still-wall-decor-cj-water-hyacinth-round-38.webp','throw-cj-waffle-blanket-200x230-beige':'assets/renders/wheel-studio/warm-modern/master/bench-throw/bench-throw-cj-waffle-blanket-200x230-beige.png'}
def opt(f,s,k): return M[f]['wheels'][s]['order'][k]
def layer(f,s,k):
    a=cv2.imread(R+M[f]['wheels'][s]['sets'][opt(f,s,k)]['layer'],-1).astype(np.float32);return a
def crop(a,one=False,bg=236):
    ys,xs=np.where(a[...,3]>40);x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1
    if one:x1=min(x1,x0+one)
    a=a[y0:y1,x0:x1];al=a[...,3:]/255;return a[...,:3]*al+bg*(1-al)
def ref(f,s,k):
    o=opt(f,s,k)
    if o in STILL: return cv2.imread(R+STILL[o]).astype(np.float32)
    g='mb1' if f=='mb0' and s in('pouf','planter','nightstand-vase') else f
    return crop(layer(g,s,k),{'bedside-sconces':170,'candle-holders':100}.get(s,False))
def tiles(items,cols,cw=640,ch=480):
    T=[]
    for n,im in items:
        c=np.full((ch,cw,3),236,np.uint8);s=min((cw-40)/im.shape[1],(ch-70)/im.shape[0],4);i=cv2.resize(im.clip(0,255).astype(np.uint8),None,fx=s,fy=s,interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC);h,w=i.shape[:2];y=(ch-50-h)//2+5;x=(cw-w)//2;c[y:y+h,x:x+w]=i
        cv2.putText(c,n,(12,ch-14),0,.8,(20,20,20),2,cv2.LINE_AA);T.append(c)
    while len(T)%cols:T.append(np.full((ch,cw,3),236,np.uint8))
    return np.vstack([np.hstack(T[i:i+cols]) for i in range(0,len(T),cols)])
def collage(base,ls):
    o=base.copy()
    for a in ls: al=a[...,3:]/255;o=o*(1-al)+a[...,:3]*al
    return o
