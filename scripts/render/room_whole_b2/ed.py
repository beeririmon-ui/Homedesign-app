"""ed.py <spec.json> <name> [--dry|--blend]: one in-room crop edit. spec[name] = {base, out, id, crop [x0,y0,x1,y1] (square), grey ["poly"...], boxes [["1","x0,y0 x1,y1"]...], prompt, extra [files or "plate:<png>"], region "poly", feather, tone}.
Old products are blanked with grey so the model draws them again; the crop comes back registered as a whole, only the region around the redrawn products is laid in with a wide soft seam. No product is ever moved, scaled or shaded in code."""
import sys,os,json,subprocess,cv2,numpy as np
D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D);import blend as B
S='/tmp/claude-0/s/413234451779/scratchpad/rwb2/'
P=lambda s:np.int32([tuple(map(int,p.split(','))) for p in s.split()])
def rect(s):
    q=P(s)
    if len(q)==2: (a,b),(c,d)=q;q=np.int32([(a,b),(c,b),(c,d),(a,d)])
    return q
def main(sp,n):
    j=json.load(open(sp))[n];x0,y0,x1,y1=j['crop'];base=cv2.imread(S+j['base']);assert base.shape==(1530,2720,3);s=2048/(x1-x0);T=S+f'c/{n}';os.makedirs(S+'c',exist_ok=True)
    up=lambda i:cv2.resize(i[y0:y1,x0:x1],None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
    if '--blend' not in sys.argv:
        if j.get('clean'):   # empty room (plate, tone fitted) under the products to redraw
            q=[tuple(p) for p in rect(j['clean'])];ob=rect(j.get('cleanobj') or j['clean']).tolist()
            pl=cv2.imread(S+'in/'+j['frame']+'-plate.png')[y0:y1,x0:x1].astype(np.float32);fb=base.astype(np.float32)
            e,a=B.fit(fb,pl,j['crop'],q,j.get('cf',10),tone=True,obj=ob,reg=False);fb[y0:y1,x0:x1]=fb[y0:y1,x0:x1]*(1-a[...,None])+e*a[...,None];base=fb.clip(0,255).astype(np.uint8)
        cv2.imwrite(T+'-base.png',base);im=base.copy()
        if j.get('sil'):
            z=np.load(S+'in/'+j['frame']+'-sil.npz')
            for g in j['sil']:
                g,_,k=g.partition('+');m=np.unpackbits(z[g]).reshape(1530,2720);k=int(k or 4);im[cv2.dilate(m,cv2.getStructuringElement(2,(2*k+1,2*k+1)))>0]=128
        if j.get('ring'): m=np.zeros((1530,2720),np.uint8);cv2.fillPoly(m,[P(j['ring'])],1);im[m>0]=base[m>0]
        for g in j.get('grey',[]): cv2.fillPoly(im,[rect(g)],(128,128,128))
        for q,bgr in j.get('paint',[]): cv2.fillPoly(im,[P(q)],tuple(map(int,bgr.split(','))))
        for q,bgr in j.get('lines',[]): cv2.polylines(im,[P(q)],False,tuple(map(int,bgr.split(','))),2,cv2.LINE_AA)
        c=up(im);cv2.imwrite(T+'-in.png',c);ins=[T+'-in.png']
        if j.get('boxes'):
            for t,b in j['boxes']:
                q=((P(b)-[x0,y0])*s).astype(int)
                if len(q)==2: cv2.rectangle(c,tuple(map(int,q[0])),tuple(map(int,q[1])),(255,0,255),6);o=q[0]
                else: cv2.polylines(c,[q.reshape(-1,1,2).astype(np.int32)],True,(255,0,255),6);o=q[0]
                cv2.putText(c,t,(int(o[0]),int(o[1])-10),0,1.3,(255,0,255),4)
            cv2.imwrite(T+'-box.png',c);ins.append(T+'-box.png')
        for e in j.get('extra',[]):
            if e.startswith('plate:'): cv2.imwrite(T+'-pl.png',up(cv2.imread(S+e[6:])));ins.append(T+'-pl.png')
            else: ins.append(S+e)
        open(T+'.txt','w').write(j['prompt'])
        if '--dry' in sys.argv: return
        r=subprocess.run(['python3.12',D+'/call.py',j['id'],T+'.txt',T+'-out.png',*ins,'--ar',j.get('ar','1:1')],capture_output=True,text=True);print(n,r.stdout.strip(),r.stderr[-300:])
        if r.returncode: return
    base=cv2.imread(T+'-base.png');poly=[tuple(p) for p in rect(j.get('region') or j['grey'][0])]
    obj=rect(j['obj']).tolist() if j.get('obj') else poly
    e,a=B.fit(base.astype(np.float32),B.load(T+'-out.png'),j['crop'],poly,j.get('feather',26),tone=j.get('tone',True),obj=obj,reg=j.get('reg',True))
    b=base.astype(np.float32);b[y0:y1,x0:x1]=b[y0:y1,x0:x1]*(1-a[...,None])+e*a[...,None];b=b.clip(0,255).round().astype(np.uint8);cv2.imwrite(T+'-new.png',b)
    v=cv2.resize(b[y0:y1,x0:x1],(900,int(900*(y1-y0)/(x1-x0))),interpolation=3);cv2.imwrite(T+'-v.jpg',v)
    json.dump(dict(crop=j['crop'],poly=[list(map(int,p)) for p in poly]),open(T+'-m.json','w'))
if __name__=='__main__': main(sys.argv[1],sys.argv[2])
