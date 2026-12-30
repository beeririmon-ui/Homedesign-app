"""room_whole/build.py: the whole-room wheel, driven by one config per room. Needs $ISNET (isnet-general-use.onnx) and $ORTLIB (see rw.isnet).
  build.py sheet  <config.json> <sheet name>   contact sheet for the model: guides on the empty room, one cell per option
  build.py check  <config.json> <sheet name>   did the model edit the sheet, or draw a new one? (correlation under 0.85 = throw it away, send the same call again)
  build.py cut    <config.json> <out.pkl>      every item of the config -> object + relight pair, saved for export.write
config: {"dir": work folder, "bases": {"mb0": "mb0-plate.png", "mb0-e1": ...},   pictures of the canvas size; relative to dir
 "sheets": {"Y": {"cols":4,"rows":2,"result":"r-sY.png","cells":[{"base":"mb0","guide":"file.png on the canvas, RGBA, optional","box":[cx,cy,w]}]}},
 "items": [{"frame","slot","option","z","base","from":["Y",0] or a picture name,"seed":[x0,y0,x1,y1],"how":"isnet|grab|diff","prior":"mask.png","margin":70,"fade":60,"poly":[[x,y]..],"cords":[box..],"mask":{..seed_mask args},"light":{..relight args}}]}
seed: generous box round the item. "light" for things that lie on coloured neighbours: {"sat":0,"tint":0.12}; for textiles also {"lighten":false}."""
import sys,json,pickle,os,cv2,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import rw,atlas as A
def P(c,f): return f if os.path.isabs(f) else os.path.join(c['dir'],f)
def boxes(s): return [A.box(*q['box'],s['cols'],s['rows']) for q in s['cells']]
def seen(a,b):
    a,b=[cv2.resize(cv2.cvtColor(i,cv2.COLOR_BGR2GRAY),(172,96),interpolation=cv2.INTER_AREA).astype(float).ravel() for i in(a,b)];return float(np.corrcoef(a,b)[0,1])
def cell(c,name,i,base):
    s=c['sheets'][name];b=boxes(s)[i];o=A.back(cv2.imread(P(c,s['result'])),base.clip(0,255).astype(np.uint8),i,b,s['cols'],s['rows']).astype(np.float32);e=rw.fit(base,o,b,m=0,thr=26,verbose=f'{name}{i}');r=base.copy();r[b[1]:b[3],b[0]:b[2]]=e;return b,r
def cut(c,it):
    base=rw.load(P(c,c['bases'][it['base']]));lim=(0,0,rw.W,rw.H)
    if isinstance(it['from'],list): lim,C=cell(c,*it['from'],base)
    else: C=rw.load(P(c,c['bases'][it['from']]))
    x0,y0,x1,y1=it['seed'];m=it.get('margin',70);B=(max(x0-m,lim[0]),max(y0-m,lim[1]),min(x1+m,lim[2]),min(y1+m,lim[3]));s=(slice(B[1],B[3]),slice(B[0],B[2]));cr,b=C[s],base[s]
    pr=cv2.imread(P(c,it['prior']),0)[s]>127 if 'prior' in it else None
    a=rw.seed_mask(cr,b,(x0-B[0],y0-B[1],x1-B[0],y1-B[1]),it.get('how','isnet'),pr,**it.get('mask',{}))
    for q in it.get('cords',[]):   # box round a hanging cord: its difference to the empty wall is the cord
        d=np.abs(cv2.GaussianBlur(cr,(0,0),.6)-cv2.GaussianBlur(b,(0,0),3)).max(2);t=np.zeros_like(a);t[q[1]-B[1]:q[3]-B[1],q[0]-B[0]:q[2]-B[0]]=1;a=np.maximum(a,np.clip((d-16)/26,0,1)*t)
    if 'poly' in it: k=np.zeros((rw.H,rw.W),np.uint8);cv2.fillPoly(k,[np.int32(it['poly'])],1);a=a*cv2.GaussianBlur(k.astype(np.float32),(0,0),1)[s]
    r=rw.relight(cr,b,a,it.get('fade',60),B,**it.get('light',{}));o=np.dstack([rw.spill(cr,a).clip(0,255),a*255]).round().astype(np.uint8);o[a==0]=0;D,L=rw.pair(r)
    return dict(box=B,obj=o,dark=D,light=L if L.max()>1 else None,z=it['z'])
def join(p,q):
    """two halves of one option (left and right lamp) -> one layer"""
    B=[p['box'],q['box']];x0,y0=min(b[0] for b in B),min(b[1] for b in B);x1,y1=max(b[2] for b in B),max(b[3] for b in B);o=np.zeros((y1-y0,x1-x0,4),np.uint8);d=np.full((y1-y0,x1-x0,3),255,np.uint8);l=np.zeros_like(d)
    for t in(p,q):
        X,Y=t['box'][0]-x0,t['box'][1]-y0;h,w=t['obj'].shape[:2];s=(slice(Y,Y+h),slice(X,X+w));o[s]=np.where(t['obj'][...,3:]>0,t['obj'],o[s]);d[s]=np.minimum(d[s],t['dark'])
        if t['light'] is not None:l[s]=np.maximum(l[s],t['light'])
    return dict(box=(x0,y0,x1,y1),obj=o,dark=d,light=l if l.max()>1 else None,z=p['z'])
if __name__=='__main__':
    cmd,c=sys.argv[1],json.load(open(sys.argv[2]))
    if cmd=='sheet':
        s=c['sheets'][sys.argv[3]];Q=[]
        for q,b in zip(s['cells'],boxes(s)):
            im=rw.load(P(c,c['bases'][q['base']]))
            if q.get('guide'): g=cv2.imread(P(c,q['guide']),-1).astype(np.float32);al=g[...,3:]/255;im=im*(1-al)+g[...,:3]*al
            Q.append((im,b))
        cv2.imwrite(P(c,f'in-{sys.argv[3]}.png'),A.make(Q,s['cols'],s['rows']))
    elif cmd=='check':
        v=seen(cv2.imread(P(c,f'in-{sys.argv[3]}.png')),cv2.imread(P(c,c['sheets'][sys.argv[3]]['result'])));print(round(v,3),'ok' if v>.85 else 'NEW PICTURE: throw away');sys.exit(v<=.85)
    else:
        out={}
        for i in c['items']: k=(i['frame'],i['slot'],i['option']);r=cut(c,i);out[k]=join(out[k],r) if k in out else r
        pickle.dump(out,open(sys.argv[3],'wb'));print('cut',len(out))
