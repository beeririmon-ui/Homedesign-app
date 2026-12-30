"""gate2.py [ids]: the two gates that were missing. (1) proportions: the seen height/width against the card's cm, for every camera height of 0-32 degrees and turn of 0-45 the studio uses, +-8%;
(2) backdrop: patches lighter than the field, a shadow blob that does not touch the product. hue and edge are written for the eye only: a real warm shadow trips them"""
import os,sys,json; S=os.environ.get('W_STILLS30','/tmp/claude-0/s/413234451779/scratchpad/stills').rstrip('/')+'/'; sys.path.insert(0,S)
import numpy as np,cv2
REPO='/home/user/homedesign-app/'; MF=json.load(open(REPO+'assets/renders/stills-2026-12-30/manifest.json'))['stills']
FOLD=('bedding','bedspread','throw','curtain','runner','towel','sofa-cover','slipcover','shower','pad-','bench-cushion','flat-cushion','pack','macrame','bath-mat','blind','sheet','rug','pillowcase','roman')
q_lying=lambda r:False
def ratio(ids,row):
    p=row['products'][0]; d=p['dims_cm'] or {}; w,h,z=d.get('width'),d.get('height'),d.get('depth'); k=p['slot'] or ''; t=p['card_id']
    if any(f in t or f in k for f in FOLD): return None,'folded textile'
    if not w or not h: return None,'no height or width on the card'
    if 'board' in t and h<6 and q_lying(row): return None,'a board lying flat'
    if row.get('two') or 'pair' in ids or 'set' in t: return None,'more than one piece: by eye'
    if 'cushion' in t and 'bench' not in t and 'pad' not in t: z=.22*w
    if h<6 and z and z>1.2*w: h,z=z,h      # a board: its length stands
    z=z or w; R=[]; up=('cushion' in t) or any(q in t for q in ('sconce','wall','hook','board','lamp')); E_=np.arange(0,13,3) if up else np.arange(8,27,3); T_=np.arange(0,31,5) if up else np.arange(0,46,5)
    for e in np.radians(E_):
        for y in np.radians(T_):
            a=(w*np.cos(y)+z*np.sin(y)); R.append((h*np.cos(e)+(w*np.sin(y)+z*np.cos(y))*np.sin(e))/a)
    return (min(R),max(R)),None
def back(i,png=None,mask=None):
    im=cv2.imread(png or S+f'out/{i}.png').astype(np.float32)/255; L=cv2.cvtColor(im,cv2.COLOR_BGR2LAB); m=cv2.imread(mask or S+f'out/{i}-mask.png',0)>127; d=cv2.distanceTransform((~m).astype(np.uint8),cv2.DIST_L2,5); B=np.dstack([cv2.GaussianBlur(L[...,c],(0,0),2.5) for c in range(3)]); far=d>7
    light=far&(B[...,0]>93.); D=np.clip(92-B[...,0],0,None); hue=far&((B[...,2]<2.)|(B[...,1]>5.5)|(B[...,2]>17)); gx=cv2.Sobel(B[...,0],cv2.CV_32F,1,0)/8; gy=cv2.Sobel(B[...,0],cv2.CV_32F,0,1)/8; edge=(d>32)&(np.hypot(gx,gy)>.75)
    sh_=(D>2.2)&~m; n,lb,st,_=cv2.connectedComponentsWithStats(sh_.astype(np.uint8)); det=0
    for z in range(1,n):
        if st[z,4]>1500 and d[lb==z].min()>12: det=max(det,int(st[z,4]))
    ar=lambda q:int(max([0]+list(cv2.connectedComponentsWithStats(q.astype(np.uint8))[2][1:,4]))); return dict(light=ar(light),hue=ar(hue),edge=ar(edge),detached=det,maxL=round(float(B[...,0][far].max()),1))
def run(ids=None,quiet=False):
    G={}
    for r in MF:
        i=r['still'][10:]
        if ids and i not in ids: continue
        q=json.load(open(S+f'out/{i}.json')); rg,why=ratio(i,r); b=back(i); bad=[]
        if rg and not(rg[0]*.92<=q['hw']<=rg[1]*1.08): bad.append('proportion')
        if b['light']>9000: bad.append('light patch')
        if b['detached']: bad.append('detached shadow')
        G[i]=dict(seen=q['hw'],card_range=[round(float(x),2) for x in rg] if rg else why,backdrop=b,flags=bad)
        if bad and not quiet: print(i,bad,q['hw'],G[i]['card_range'],b)
    return G
if __name__=='__main__': g=run(sys.argv[1:]); print(len(g),'checked',sum(bool(x['flags']) for x in g.values()),'flagged'); json.dump(g,open(S+'gate2.json','w'),indent=0)
