import subprocess,json,os,sys; sys.path.insert(0,'/home/user/homedesign-app/scripts/render')
import cv2,numpy as np, fb148_edge as ED, fb158_lib as F
from wall import SETS,W,compose
T='/home/user/homedesign-app/assets/renders/tools/stills/pixcheck.py'; env=dict(os.environ,HD_SCRATCH=W+'pix'); G={}
def px(p,k,m):
    r=subprocess.run(['python3.12','-I','-B',T,p,k,m],capture_output=True,text=True,env=env)
    try: q=json.loads(r.stdout); return dict(verdict=q.get('verdict'),photos=q.get('photos'),inliers=q.get('max_inliers'),ncc=(q.get('worst') or {}).get('ncc_hf'))
    except Exception: return dict(verdict='ERR '+(r.stdout+r.stderr)[-300:])
for i in ['patina-set','green-cruet-set','plaid-green','ring-board','curtain-diamond','hyacinth-round-bin','x-tassel-curtain']: G[i]=dict(pix=px(W+f'st/out/{i}.png',i,W+f'st/out/{i}-mask.png')); print(i,G[i])
for i,q in SETS.items():
    L=cv2.imread(W+f'wall/{i}-layer.png',-1); S=cv2.imread(W+f'wall/{i}-shadow.png',0); y,x=np.nonzero(L[...,3]); b=(x.min(),y.min(),x.max()+1,y.max()+1); fr=cv2.imread(W+f'wall/{i}-frame.png'); c=fr[b[1]-20:b[3]+20,b[0]-20:b[2]+20]; a=L[b[1]-20:b[3]+20,b[0]-20:b[2]+20,3]
    cv2.imwrite(W+'v/x3.png',cv2.resize(c,None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC)); cv2.imwrite(W+'v/x3m.png',cv2.resize(a,None,fx=3,fy=3)); g=dict(still=px(W+f'wall/{i}-still.png',i,W+f'wall/{i}-still-mask.png'),room_x3=px(W+'v/x3.png',i,W+'v/x3m.png'),jag=ED.jag(L),bbox=[int(v) for v in b])
    area=(L[...,3]>0)|(S<255); base=compose(q['frame'],(L*0,np.full_like(S,255)),q['hide'],{'framed-art':(cv2.imread(W+'wall/pair-layer.png',-1),cv2.imread(W+'wall/pair-shadow.png',-1))} if i=='MED' else {}); g['rnd2_px_outside']=int((np.abs(np.clip(base,0,255).round()-fr).max(2)>0)[~area].sum())
    n={}
    for r in F.frame(q['frame'])['rows']:
        if r['slot'] in q['hide'] or (i=='MED' and r['slot']=='framed-art'): continue
        o=int(((F.im(r['layer'])[...,3]>12)&(L[...,3]>12)).sum())
        if o: n[r['slot']]=o
    g['overlap_px']=n; g['shadow_min']=int(S.min()); g['black_p0.5']=round(float(np.percentile(L[L[...,3]>250][:,:3].mean(1),.5)),1); G[i]=g; print(i,g)
json.dump(G,open(W+'gates.json','w'),indent=1)
