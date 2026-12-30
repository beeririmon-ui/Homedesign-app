"""masks.py: default-layer silhouettes per frame (from the site manifests) -> in/<frame>-sil.npz, used only as size-true grey holes for the model."""
import json,cv2,numpy as np
R='/home/user/homedesign-app/';S='/tmp/claude-0/s/413234451779/scratchpad/rwb2/in/'
W='assets/renders/dining/warm-modern/stage1-2026-11-20/';J='assets/renders/dining/japandi/dj-2026-12-05/'
def go(k,layers,root):
    o={}
    for l in layers:
        if not l.get('default',True): continue
        n=l['slot']+('2' if l['slot'] in o else '')
        a=cv2.imread(R+root+l['layer'],-1)
        if a is None: print('no',l['layer']);continue
        a=a[...,3];a=cv2.resize(a,(2720,1530)) if a.shape!=(1530,2720) else a
        o[n]=np.packbits(a>110);y,x=np.where(a>110);print(k,n,x.min(),y.min(),x.max(),y.max())
    np.savez_compressed(S+k+'-sil.npz',**o)
m=json.load(open(R+W+'manifest-fb16-fb94.json'))['layers']
for f in('D1','D2'): go(f.lower(),[l for l in m if l['frame']==f and l['default']],W)
go('dj',json.load(open(R+J+'layers/manifest-fix3-fb94b-D2J.json'))['frames']['D2-J']['layers'],J)
go('b1',json.load(open(R+'site/tools/tour/fb148/bath-b1.modern-country.manifest.json'))['layers'],'')
go('mb0',json.load(open(R+'site/tools/tour/fb148/master.nordic.manifest.json'))['layers'],'')
# D1/D2: the site shows manifest.frame_box, so the working canvas (and the delivered picture) is that view at 2720x1530
M=np.float32([[2720/(2642.5118-77.4882),0,0],[0,1530/(1486.5699-43.4301),0]]);M[0,2]=-77.4882*M[0,0];M[1,2]=-43.4301*M[1,1]
for k,p in(('d1','plate-D1-fb16.png'),('d2','plate-D2.png')):
    cv2.imwrite(S+k+'-plate.png',cv2.warpAffine(cv2.imread(R+W+p),M,(2720,1530),flags=cv2.INTER_CUBIC));z=np.load(S+k+'-sil.npz')
    np.savez_compressed(S+k+'-sil.npz',**{n:np.packbits(cv2.warpAffine(np.unpackbits(z[n]).reshape(1530,2720),M,(2720,1530),flags=cv2.INTER_NEAREST)) for n in z.files})
