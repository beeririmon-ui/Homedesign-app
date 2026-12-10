"""reg_fix1.py: register the empty-table return onto hero3 (ECC affine outside the runner zone), tone match on the table, write s5/table-empty-reg.png + a check view"""
import sys; sys.path.insert(0,'/home/user/homedesign-app/assets/renders/living-room/boho/m0b-2026-12-09/tools')
from c3lib_m0b import *
S5=f'{SP}/s5'; c=json.load(open(f'{S5}/crop.json')); X0,Y0,X1,Y1=c['crop']; cw,ch=X1-X0,Y1-Y0
h3=rd(f'{S3}/hero3.png'); r=cv2.imread(f'{S5}/raw/table-empty-r1.jpg'); print('raw',r.shape)
M=lambda p: mk(cv2.imread(p,0)>127)
RU=M(f'{S3}/masks/runner-union-t.png'); RO=dil(M(f'{S2}/runner/union-mask.png'),6); RO[1285:,1340:1480]=1; tab=M(f'{S3}/masks/table-only.png')
up=4; hc=cv2.resize(h3[Y0:Y1,X0:X1],(cw*up//2,ch*up//2),interpolation=cv2.INTER_CUBIC)
rr=cv2.resize(r,(cw*up//2,ch*up//2),interpolation=cv2.INTER_AREA)
zone=cv2.resize(dil(RU|RO,30)[Y0:Y1,X0:X1],(cw*up//2,ch*up//2),interpolation=cv2.INTER_NEAREST)
g1=cv2.cvtColor(hc,cv2.COLOR_BGR2GRAY).astype(np.float32); g2=cv2.cvtColor(rr,cv2.COLOR_BGR2GRAY).astype(np.float32)
wm=(1-zone).astype(np.uint8)
A=np.eye(2,3,dtype=np.float32)
cc,A=cv2.findTransformECC(g1,g2,A,cv2.MOTION_AFFINE,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,200,1e-6),wm,5)
print('ecc',round(cc,4),'A',np.round(A,4).tolist())
# warp the raw (at full res) into crop space
s=(cw*up//2)/r.shape[1]; A2=A.copy(); # A maps template(hc) coords -> input(rr) coords
Sx=np.float32([[cw/(cw*up//2),0,0],[0,ch/(ch*up//2),0]])
# build map: for crop pixel (x,y) -> hc coords (x*k) -> rr coords via A -> raw coords /s
k=(cw*up//2)/cw; yy,xx=np.mgrid[0:ch,0:cw].astype(np.float32); hx,hy=xx*k,yy*k
rx=(A[0,0]*hx+A[0,1]*hy+A[0,2]); ry=(A[1,0]*hx+A[1,1]*hy+A[1,2]); rs=r.shape[1]/(cw*up//2)
big=cv2.resize(r,(cw*k.__int__() if False else r.shape[1],r.shape[0]))
reg=cv2.remap(cv2.GaussianBlur(r,(0,0),rs*0.45),(rx*rs).astype(np.float32),(ry*rs).astype(np.float32),cv2.INTER_AREA if False else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
hcr=h3[Y0:Y1,X0:X1]
out_zone=(1-dil(RU|RO,30)[Y0:Y1,X0:X1]).astype(bool)
d=np.abs(reg.astype(int)-hcr.astype(int)).mean(2); print('reg vs hero outside zone: mean',round(float(d[out_zone].mean()),2),'p95',round(float(np.percentile(d[out_zone],95)),1))
# tone: per-channel gain on visible table near the zone (table, outside zone, within 80px)
tv=(tab[Y0:Y1,X0:X1]>0)&out_zone&(dil(RU|RO,90)[Y0:Y1,X0:X1]>0)
g=[float(np.median(hcr[...,i][tv]+1)/np.median(reg[...,i][tv]+1)) for i in range(3)]; print('tone gain bgr',[round(x,3) for x in g],'n',int(tv.sum()))
regt=np.clip(reg.astype(np.float32)*np.array(g)[None,None,:],0,255).astype(np.uint8)
full=h3.copy(); full[Y0:Y1,X0:X1]=regt; cv2.imwrite(f'{S5}/table-empty-reg.png',full)
json.dump(dict(ecc=round(float(cc),4),A=np.round(A,5).tolist(),tone_gain_bgr=g,crop=c['crop']),open(f'{S5}/reg.json','w'))
v=np.hstack([hcr,regt]); cv2.imwrite(f'{S5}/reg-view.jpg',cv2.resize(v,(1400,int(1400*ch/(2*cw)))),[cv2.IMWRITE_JPEG_QUALITY,88])
