"""Write mb0/mb1, the cushion patches (RGBA + json) and check that patch over the finished picture gives the accepted picture and leaves the rest untouched."""
import sys,os,json,cv2,numpy as np
sys.argv=[''];sys.path.insert(0,os.path.dirname(__file__));import blend as B
S='/tmp/claude-0/s/413234451779/scratchpad/pbm/';R='/home/user/homedesign-app/';O=R+'assets/renders/pilot-boho-master-2026-12-30/'
P=lambda s:[tuple(map(int,p.split(','))) for p in s.split()]
A='cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master-'
R0=P("1015,745 1230,735 1500,735 1690,745 1690,935 1600,960 1560,985 1200,995 1150,950 1015,940");C0=(1000,680,1712,1080)
R1=P("1130,700 1230,680 1560,680 1640,760 1620,860 1520,905 1300,915 1180,890 1130,850");C1=(1000,600,1712,1000)
J={'mb0':('b10',C0,16,[(A+'olive-green-1pcs',None,R0,None),
 ('cushions-cj-washed-cotton-frayed-rust-orange','e-rust',R0,P("1205,840 1450,765 1555,925 1300,985")),
 (A+'linen-1pcs-30x50','e-linen',R0,P("1190,795 1490,755 1550,925 1230,970")),
 ('cushions-cj-woven-jute-band-45-middle-linen-45x45','e-jute2',R0,P("1205,815 1445,760 1545,930 1295,980"))]),
 'mb1':('n6',C1,14,[(A+'olive-green-1pcs',None,R1,None),('cushions-cj-woven-jute-band-45-middle-linen-45x45','f-jute',R1,P("1230,735 1440,695 1500,860 1290,895"))])}
for fr,(b,box,fe,opts) in J.items():
    im=cv2.imread(S+b+'.png');cv2.imwrite(O+fr+'.png',im);base=im.astype(np.float32);x0,y0,x1,y1=box;D=f'{O}patches/{fr}/cushions/';os.makedirs(D,exist_ok=True);rows=[]
    for i,(pid,ed,poly,keep) in enumerate(opts):
        if ed: e,a=B.fit(base,B.load(S+ed+'.png'),box,poly,fe,keep=keep)
        else:
            m=np.zeros((y1-y0,x1-x0),np.uint8);cv2.fillPoly(m,[np.int32([(px-x0,py-y0) for px,py in poly])],255);e=base[y0:y1,x0:x1];a=cv2.GaussianBlur(m,(0,0),fe/2.2).astype(np.float32)/255
        a=np.where(a<.006,0,a);p=np.dstack([e.clip(0,255),a*255]).round().astype(np.uint8);p[a==0]=0;cv2.imwrite(D+pid+'.png',p)
        q=p.astype(np.float32);al=q[...,3:]/255;o=base.copy();o[y0:y1,x0:x1]=base[y0:y1,x0:x1]*(1-al)+q[...,:3]*al;o=o.round().astype(np.uint8);d=np.abs(o.astype(int)-im).max(2);d[y0:y1,x0:x1]=0
        edge=max(p[0,:,3].max(),p[-1,:,3].max(),p[:,0,3].max(),p[:,-1,3].max());print(fr,pid,'outside diff',d.max(),'alpha at patch border',edge);cv2.imwrite(S+f'fin-{fr}-{i}.png',o)
        rows.append(dict(order=i,product=pid,card_id=pid if pid.startswith('x') else ('cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master' if pid.startswith(A) else 'cushions-cj-washed-cotton-frayed' if 'frayed' in pid else 'cushions-cj-woven-jute-band-45'),default=i==0,file=f'{pid}.png',x=x0,y=y0,w=x1-x0,h=y1-y0,blend='normal, straight alpha, over the finished picture'))
    json.dump(dict(id=f'pilot-boho-master-{fr}-cushions',canvas=[2720,1530],base=f'assets/renders/pilot-boho-master-2026-12-30/{fr}.png',slot='cushions',options=rows),open(D+'patches.json','w'),indent=1)
