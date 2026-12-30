"""room_whole/export.py: write the wheel files of a frame and rebuild pictures from them.
write(OUT, frame, dir, order, plate, default, extra) : OUT[(frame,slot,option)] = dict(box,obj,dark,light,z) from build.py / rw.py -> layers/<frame>/<slot>/<option>.png, relight/<frame>/<slot>/<option>--dark.webp / --light.webp, rows for manifest.json
picture(manifest, frame, choice) : plate, then per slot in z order: below x dark / (1 - light), then the object. The same three steps in a browser: multiply, color-dodge, normal."""
import os,json,cv2,numpy as np,rw
def write(OUT,frame,root,order,cards,fixed=()):
    rows={}
    for (f,s,o),q in OUT.items():
        if f!=frame or (s not in fixed and o not in order.get(s,[])): continue
        x0,y0,_,_=q['box'];a=q['obj'][...,3];ys,xs=np.where(a>0);X0,X1,Y0,Y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1
        d=f'layers/{f}/{s}';os.makedirs(f'{root}/{d}',exist_ok=True);cv2.imwrite(f'{root}/{d}/{o}.png',q['obj'][Y0:Y1,X0:X1],[cv2.IMWRITE_PNG_COMPRESSION,9])
        r=dict(product=o,card_id=cards.get(o,o),object=dict(file=f'{d}/{o}.png',x=int(x0+X0),y=int(y0+Y0),w=int(X1-X0),h=int(Y1-Y0)))
        for k,neutral in(('dark',255),('light',0)):
            m=q[k]
            if m is None: continue
            b=np.abs(cv2.GaussianBlur(m,(0,0),1).astype(int)-neutral).max(2)>1
            if not b.any(): continue
            ys,xs=np.where(b);p=(max(0,ys.min()-2),ys.max()+3,max(0,xs.min()-2),xs.max()+3);c=m[p[0]:p[1],p[2]:p[3]];d2=f'relight/{f}/{s}';os.makedirs(f'{root}/{d2}',exist_ok=True)
            cv2.imwrite(f'{root}/{d2}/{o}--{k}.webp',c,[cv2.IMWRITE_WEBP_QUALITY,96]);r[k]=dict(file=f'{d2}/{o}--{k}.webp',x=int(x0+p[2]),y=int(y0+p[0]),w=c.shape[1],h=c.shape[0],blend='multiply' if k=='dark' else 'color-dodge')
        rows.setdefault(s,dict(z=q['z'],options=[]))['options'].append(r)
    for s in rows:
        if s in order: rows[s]['options'].sort(key=lambda r:order[s].index(r['product']))
    return rows
_C={}
def _rd(p):
    if p not in _C:_C[p]=cv2.imread(p,-1)
    return _C[p]
def picture(root,man,frame,choice=None):
    F=man['frames'][frame];im=cv2.imread(f"{root}/{F['plate']}").astype(np.float32);choice=choice or {}
    for s,w in sorted(F['slots'].items(),key=lambda t:t[1]['z']):
        o=choice.get(s,w['default']);r=next((r for r in w['options'] if r['product']==o),None)
        if r is None: raise KeyError((s,o))
        if r.get('in_plate'): continue
        for k in('dark','light'):
            if k in r: rw.over(im,r[k]['x'],r[k]['y'],None,**{k:_rd(f"{root}/{r[k]['file']}")[...,:3]}) if k=='dark' else _light(im,r[k],root)
        rw.over(im,r['object']['x'],r['object']['y'],_rd(f"{root}/{r['object']['file']}"))
    return im.clip(0,255).round().astype(np.uint8)
def _light(im,q,root):
    m=_rd(f"{root}/{q['file']}")[...,:3].astype(np.float32);s=im[q['y']:q['y']+q['h'],q['x']:q['x']+q['w']];s[:]=np.minimum(s/(1-m/255*.9999),255)
