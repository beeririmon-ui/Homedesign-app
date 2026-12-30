"""ed.py <name>... [--dry|--re]: one in-room crop edit per name of specs.S.
The old product goes: the empty plate is laid back under it (tone of the room picture, soft seam); the new product's silhouette at card size is
greyed out; the model draws it there, in the room light. ed.apply() lays the answer over the picture: the crop is registered as a whole
(under 5 px at the corners, otherwise not at all), only the region round the redrawn products goes in with a wide soft seam.
No product is moved, scaled, turned or shaded in code."""
import sys,os,json,subprocess,cv2,numpy as np
import blend as B
D='/tmp/claude-0/s/413234451779/scratchpad/rwf1/'
P=lambda s:np.int32([tuple(map(float,p.split(','))) for p in s.split()])
def rect(s):
    q=P(s)
    if len(q)==2: (a,b),(c,d)=q;q=np.int32([(a,b),(c,b),(c,d),(a,d)])
    return q
def pic(f,k): return cv2.imread(D+f).astype(np.float32)
def okreg(c,e,out):
    g=lambda i:cv2.GaussianBlur(cv2.cvtColor(i.clip(0,255).astype(np.uint8),6),(0,0),1.2);W=np.eye(2,3,dtype=np.float32);h,w=c.shape[:2]
    try: _,W=cv2.findTransformECC(g(c),g(e),W,cv2.MOTION_AFFINE,(3,120,1e-6),out,5)
    except cv2.error: return False
    q=np.float32([[0,0,1],[w,0,1],[0,h,1],[w,h,1]]);d=np.abs(q@W.T-q[:,:2]).max();print('corner drift %.1f'%d);return d<5
def clean(im,j):
    if j.get('fill'):   # old lamp on a lit wall: smooth fill from the wall round it, with the grain of the plate
        q=rect(j['fill']);x0,y0=q.min(0)-60;x1,y1=q.max(0)+60;x1=min(x1,2720);m=np.zeros(im.shape[:2],np.uint8);cv2.fillPoly(m,[q],1);c=im[y0:y1,x0:x1].copy();k=m[y0:y1,x0:x1]>0
        lo=cv2.GaussianBlur(c,(0,0),1.5);f=lo.copy();f[k]=lo[~k].mean(0)
        for s in (41,21,11,5,3):
            for _ in range(120): f[k]=cv2.blur(f,(s,s))[k]
        pl=cv2.imread(D+f"pl-{j['k']}.png").astype(np.float32)[y0:y1,x0:x1];f+=pl-cv2.GaussianBlur(pl,(0,0),3)
        a=cv2.GaussianBlur(k.astype(np.float32),(0,0),2.5)[...,None];im[y0:y1,x0:x1]=c*(1-a)+f*a
    B.TH=j.get('th',40)
    for q in j.get('clean',[]):
        q=rect(q);x0,y0=np.maximum(q.min(0)-j.get('cpad',90),0);x1,y1=np.minimum(q.max(0)+j.get('cpad',90),(2720,1530));pl=cv2.imread(D+f"pl-{j['k']}.png").astype(np.float32)[y0:y1,x0:x1]
        poly=[tuple(map(int,p)) for p in q];e,a=B.fit(im,pl,(x0,y0,x1,y1),poly,j.get('cf',14),reg=False,obj=[tuple(map(int,p)) for p in (rect(j['cobj']) if j.get('cobj') else q)])
        im[y0:y1,x0:x1]=im[y0:y1,x0:x1]*(1-a[...,None])+e*a[...,None]
    B.TH=40
    return im
def prep(n,j):
    x0,y0,x1,y1=j['crop'];im=clean(pic(j['base'],0),j)
    if j.get('pre'): im=j['pre'](im)
    im=im.clip(0,255).astype(np.uint8);s=j.get('W',1024)/(x1-x0);up=lambda i:cv2.resize(i[y0:y1,x0:x1],None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC);g=im.copy()
    for q in j['grey']: cv2.fillPoly(g,[rect(q)],(128,128,128),cv2.LINE_AA)
    c=up(g);cv2.imwrite(D+f'c/{n}-in.png',c);ins=[D+f'c/{n}-in.png']
    if j.get('boxes'):
        for t,b in j['boxes']:
            q=((P(b)-[x0,y0])*s).astype(int);cv2.rectangle(c,tuple(map(int,q[0])),tuple(map(int,q[1])),(255,0,255),3);cv2.putText(c,t,(int(q[0][0]),int(q[0][1])-6),0,.8,(255,0,255),2)
        cv2.imwrite(D+f'c/{n}-box.png',c);ins.append(D+f'c/{n}-box.png')
    return ins+[D+r if not r.startswith('/') else r for r in j.get('refs',[])]
def apply(im,n,j):
    x0,y0,x1,y1=j['crop'];im=clean(im,j);e=B.load(D+f"c/{n}-out.png");q=rect(j['region']);poly=[tuple(map(int,p)) for p in q]
    c=im[y0:y1,x0:x1];h,w=c.shape[:2];m=np.zeros((h,w),np.uint8);cv2.fillPoly(m,[q-[x0,y0]],255);out=(cv2.dilate(m,np.ones((15,15)))==0).astype(np.uint8)*255
    r=okreg(c,cv2.resize(e,(w,h),interpolation=3),out)
    e,a=B.fit(im,e,j['crop'],poly,j.get('feather',24),reg=r,obj=poly,tone=j.get('tone',True),keep=[tuple(map(int,p)) for p in rect(j['keep'])] if j.get('keep') else None)
    im[y0:y1,x0:x1]=c*(1-a[...,None])+e*a[...,None];return im
def view(n,j,base):
    x0,y0,x1,y1=j['crop'];z=lambda i:cv2.resize(i[y0:y1,x0:x1].clip(0,255).astype(np.uint8),(640,int(640*(y1-y0)/(x1-x0))),interpolation=3)
    cv2.imwrite(D+f'c/{n}-v.jpg',np.hstack([z(pic(j['base'],0)),z(apply(pic(j['base'],0),n,j))]))
if __name__=='__main__':
    from specs import S
    dry='--dry' in sys.argv;re='--re' in sys.argv
    for n in [a for a in sys.argv[1:] if a[:2]!='--']:
        j=S[n]
        if not re:
            ins=prep(n,j);open(D+f'p/{n}.txt','w').write(j['prompt'])
            if dry: continue
            r=subprocess.run(['python3.12',D+'call.py',n,D+f'p/{n}.txt',D+f'c/{n}-out.png',*ins,'--ar',j.get('ar','1:1'),'--size',j.get('size','1K')],capture_output=True,text=True);print(n,r.stdout.strip(),r.stderr[-300:],flush=True)
            if r.returncode: continue
        view(n,j,None)
