"""Step 1: remove the old shadows and base lines of mb1--v2 in code, $0. Wall and ledge come from the empty-room plate, matched in tone
to the frame (low-frequency ratio measured outside the old shadows); the products keep their pixels. The sill vase stands in the sun:
its rough shadow is the projection of the vase (a solid of revolution, radius per row from its mask) along the sun vector on the sill."""
from sp import *
a=cv2.imread(O+'mb1--v2.png').astype(np.float32);e=cv2.imread(C71+'empty/MB1.png').astype(np.float32);M=dict(np.load(S+'mb1-masks.npz'))
prod=np.zeros(a.shape[:2],np.uint8)
for k,m in M.items(): prod|=m
# old shadow zones: [x0,y0,x1,y1] on the wall/ledge/table, generous
OLD=dict(shelfL=[1236,466,1424,641],shelfR=[1556,466,1748,641],right_wall=[1772,752,2040,905],right_top=[1742,893,1965,934],left_wall=[978,728,1082,834])
z=np.zeros(a.shape[:2],np.uint8)
for q in OLD.values(): z[q[1]:q[3],q[0]:q[2]]=255
ok=((z==0)&(prod==0)).astype(np.float32)     # where the frame shows the true tone
sg=45;num=cv2.GaussianBlur(a*ok[...,None],(0,0),sg);den=cv2.GaussianBlur(e*ok[...,None],(0,0),sg);ratio=np.clip(num/np.maximum(den,1e-3),.7,1.3)
ratio[cv2.GaussianBlur(ok,(0,0),sg)<.05]=1
fill=e*ratio;al=cv2.GaussianBlur(z,(0,0),5).astype(np.float32)/255;al=np.minimum(al,1)[...,None]
c=a*(1-al)+fill*al
prod=cv2.erode(prod,np.ones((3,3),np.uint8));pm=cv2.GaussianBlur(prod,(0,0),.8).astype(np.float32)[...,None]/255;c=c*(1-pm)+a*pm           # products: their own pixels
# the tray under the left vase: the black base line, inpainted in code
ln=np.zeros(a.shape[:2],np.uint8);ln[829:838,928:966]=255;ln[M['nvase']>0]=0;c8=c.clip(0,255).astype(np.uint8);c8=cv2.inpaint(c8,ln,4,cv2.INPAINT_TELEA)
pm8=prod>127;c8[pm8]=a.astype(np.uint8)[pm8];cv2.imwrite(S+'clean.png',c8)
# sill vase: projected shadow
cam=geo2.Cam.load('MB1','mediterranean');m=M['sill'];ys,xs=np.nonzero(m);yb=ys.max();xb=xs[ys>=yb-3].mean();B=cam.on('z',.75,(xb,yb-4));ppm=cam.ppm(B);sh=np.zeros(a.shape[:2],np.float32)
for y in range(ys.min(),yb+1):
  r=(xs[ys==y].max()-xs[ys==y].min()+1)/2/ppm;h=(yb-y)/ppm;ctr=B+np.array([SUN[0],SUN[1],0])*h/-SUN[2];t=np.linspace(0,2*np.pi,40)
  lay=np.zeros_like(sh);cv2.fillPoly(lay,[np.int32(np.round(cam.px(np.c_[ctr[0]+r*np.cos(t),ctr[1]+r*np.sin(t),np.full(40,.75)])))],1.);sh=np.maximum(sh,cv2.GaussianBlur(lay,(0,0),.6+h*ppm*.06))
sill=np.zeros(a.shape[:2],np.uint8);cv2.fillPoly(sill,[np.int32([(560,753),(757,749),(757,768),(560,776)])],255);sh*=cv2.GaussianBlur(sill,(0,0),1.2).astype(np.float32)/255
r=c8.astype(np.float32)*(1-.42*sh[...,None]);r[prod>127]=a[prod>127];cv2.imwrite(S+'clean-in.png',r.clip(0,255).astype(np.uint8));np.save(S+'sill-shadow.npy',sh.astype(np.float16))
json.dump(dict(old_shadow_zones=OLD,sill_base_world=B.round(3).tolist(),sun=SUN.round(3).tolist()),open(S+'clean.json','w'))
for k,q in ZONE.items(): cv2.imwrite(S+f'in-{k}.jpg',cv2.resize(r[q[1]:q[3],q[0]:q[2]].clip(0,255).astype(np.uint8),(1365,768),interpolation=cv2.INTER_CUBIC),[1,88])
