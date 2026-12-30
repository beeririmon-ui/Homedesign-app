"""gates.py ($0): colour against the SKU photos (read only, scratch), pixcheck on still and room x3, RND2, overlaps, pasted test, jag"""
import sys,os,json,subprocess; sys.path[:0]=['/home/user/homedesign-app/scripts/render','/home/user/homedesign-app/assets/renders/tools/finish']
import cv2,numpy as np, fb158_lib as F, fb148_edge as ED, pasted_test as PT
from place import P,W
R='/home/user/homedesign-app/'
def lab(p,x,y,r=9): im=cv2.imread(p); return np.median(cv2.cvtColor(np.float32(im)/255,cv2.COLOR_BGR2LAB)[int(y)-r:int(y)+r,int(x)-r:int(x)+r].reshape(-1,3),0)
def de(a,b):      # CIEDE2000
    a,b=np.float64(a),np.float64(b); C=(np.hypot(*a[1:])+np.hypot(*b[1:]))/2; G=.5*(1-np.sqrt(C**7/(C**7+25**7))); a1,a2=a[1]*(1+G),b[1]*(1+G); c1,c2=np.hypot(a1,a[2]),np.hypot(a2,b[2]); h1,h2=np.degrees(np.arctan2(a[2],a1))%360,np.degrees(np.arctan2(b[2],a2))%360; dh=h2-h1; dh-=360*round(dh/360); H=2*np.sqrt(c1*c2)*np.sin(np.radians(dh/2)); hm=h1+dh/2; L=(a[0]+b[0])/2; c=(c1+c2)/2
    T=1-.17*np.cos(np.radians(hm-30))+.24*np.cos(np.radians(2*hm))+.32*np.cos(np.radians(3*hm+6))-.2*np.cos(np.radians(4*hm-63)); Sl=1+.015*(L-50)**2/np.sqrt(20+(L-50)**2); Sc=1+.045*c; Sh=1+.015*c*T; Rt=-np.sin(np.radians(60*np.exp(-((hm%360-275)/25)**2)))*2*np.sqrt(c**7/(c**7+25**7)); x,y,z=(b[0]-a[0])/Sl,(c2-c1)/Sc,H/Sh; return float(np.sqrt(x*x+y*y+z*z+Rt*y*z))
k=800/760; t=1024/522
COL={'bus':('bus/1',dict(body=((250,372),(392,520)),wheel=((120,420),(215,590)))),'bunny-dress':('bunny/9',dict(cloth=((390*k,160*k),(218*t,160*t)),collar=((390*k,268*k),(235*t,238*t)),dress=((405*k,362*k),(243*t,317*t)))),
'bunny-striped':('bunny/8',dict(cloth=((365*k,165*k),(225*t,170*t)),bow=((402*k,262*k),(262*t,222*t)),band=((380*k,328*k),(233*t,286*t)))),'lion':('croc/19',dict(face=((360*k,262*k),(270*t,167*t)),shorts=((390*k,490*k),(255*t,362*t)),scarf=((365*k,382*k),(258*t,251*t)),mane=((290*k,200*k),(188*t,190*t)))),'monkey':('croc/21',dict(dress=((350*k,490*k),(250*t,375*t)),arm=((228*k,385*k),(184*t,305*t)),face=((370*k,170*k),(250*t,172*t)),leg2=((345*k,640*k),(292*t,417*t))))}
def colours():
    o={}
    for i,(s,d) in COL.items(): o[i]={n:dict(sku=lab(W+f'sup/{s}.img',*a).round(1).tolist(),ours=lab(W+f'st/out/{i}.png',*b).round(1).tolist()) for n,(a,b) in d.items()}; [v.update(dE00=round(de(v['sku'],v['ours']),1)) for v in o[i].values()]
    return o
env=dict(os.environ,HD_SCRATCH=W+'pix')
def px(p,key,m):
    r=subprocess.run(['python3.12','-I','-B',R+'assets/renders/tools/stills/pixcheck.py',p,key,m],capture_output=True,text=True,env=env)
    try: q=json.loads(r.stdout); return dict(verdict=q['verdict'],photos=q['photos'],inliers=q['max_inliers'],ncc=(q.get('worst') or {}).get('ncc_hf'))
    except Exception: return dict(verdict='ERR '+(r.stdout+r.stderr)[-200:])
g3=lambda s:None if s is None else (cv2.cvtColor(s,cv2.COLOR_GRAY2RGB) if s.ndim==2 else s[...,2::-1])
def room(k):
    q=P[k]; f=q['f']; L,S=cv2.imread(W+f'room/{k}-L.png',-1),cv2.imread(W+f'room/{k}-S.png',0); fr=F.frame(f); has=F.row(f,q['slot']); z=has['z'] if has else 110.; e0=F.picture(f,skip=(q['slot'],)).round(); im=cv2.imread(W+f'room/{k}-frame.png'); A=(L[...,3]>0)|(S<255); ys,xs=np.nonzero(L[...,3])
    lay,ent,done=[],[],False
    def mine(): lay.append((cv2.cvtColor(L,cv2.COLOR_BGRA2RGBA),g3(S))); ent.append(dict(name='B163',slot=q['slot'],product=q['card']))
    for r in fr['rows']:
        if r['z']>=z and not done: mine(); done=True
        if r['slot']==q['slot'] or F.im(r['layer']) is None: continue
        lay.append((cv2.cvtColor(F.im(r['layer']),cv2.COLOR_BGRA2RGBA),g3(F.im(r['shadow'])))); ent.append(dict(name=r['slot'],slot=r['slot'],product=r['product']))
    if not done: mine()
    try: o=next(r for r in PT.run_test(dict(key=f,entries=ent,frame_box=(0,0,2720,1530)),F.im(fr['plate'])[...,2::-1].copy(),lay,[])['rows'] if r['layer']=='B163'); pt={a:o.get(a) for a in('score','fails','sharp_ratio','grain_ratio','edge_rows_x1','shadow_rows_x1')}
    except Exception as x: pt=dict(error=repr(x))
    b=[int(xs.min()),int(ys.min()),int(xs.max())+1,int(ys.max())+1]; c=im[b[1]-15:b[3]+15,b[0]-15:b[2]+15]; m=L[b[1]-15:b[3]+15,b[0]-15:b[2]+15,3]; cv2.imwrite(W+f'v/{k}-x3.png',cv2.resize(c,None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC)); cv2.imwrite(W+f'v/{k}-x3m.png',cv2.resize(m,None,fx=3,fy=3))
    ov={r['slot']:n for r in fr['rows'] if r['slot']!=q['slot'] and F.im(r['layer']) is not None and (n:=int(((F.im(r['layer'])[...,3]>12)&(L[...,3]>12)).sum()))}
    return dict(bbox=b,alpha_px=int((L[...,3]>0).sum()),alpha_255_px=int((L[...,3]==255).sum()),shadow_px=int((S<255).sum()),shadow_min=int(S.min()),rnd2_outside=int((np.abs(e0-im).max(2)>0)[~A].sum()),lies_over=ov,contact=ED.contact(L,S),jag=ED.jag(L),pasted=json.loads(json.dumps(pt,default=float)),room_x3=px(W+f'v/{k}-x3.png','fb163b-'+P[k]['o'],W+f'v/{k}-x3m.png'))
if __name__=='__main__':
    a=sys.argv[1]
    if a=='col': json.dump(colours(),open(W+'g-col.json','w'),indent=1); print(json.dumps(colours()))
    elif a=='pix': r={i:px(W+f'st/out/{i}.png','fb163b-'+i,W+f'st/out/{i}-mask.png') for i in COL}; json.dump(r,open(W+'g-pix.json','w')); print(json.dumps(r))
    else: r=room(a); json.dump(r,open(W+f'g-{a}.json','w'),default=lambda v:v.item()); print(a,json.dumps(r,default=lambda v:v.item()),flush=True)
