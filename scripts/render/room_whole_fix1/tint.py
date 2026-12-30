"""tint.py: hue of three stills to the listing photo (a*, b* only, in proportion to the product's own chroma; backdrop, light, texture stay), then the numbers of the studio gate, png + webp."""
import cv2,numpy as np,json,sys;sys.path.insert(0,'/home/user/homedesign-app/scripts/render');from gemini_run import de00
O='/home/user/homedesign-app/assets/renders/room-whole-fix1-2026-12-30/stills/';import os;os.makedirs(O,exist_ok=True)
main=lambda v:np.median(v[(v[:,0]>=np.percentile(v[:,0],25))&(v[:,0]<=np.percentile(v[:,0],85))],0)
T={'chamberstick-scroll':((52,4.5,18),.8,None),'rope-basket-sconce':((61,10.8,35.8),.6,(.3,.6,.68,.8)),'ribbed-taper-pumps':((43.6,14.7,20.8),.75,(.18,.42,.8,.75))};R={}
for n,(t,k,b) in T.items():
    i=cv2.imread(f'st/out/{n}.png').astype(np.float32)/255;L=cv2.cvtColor(i,cv2.COLOR_BGR2LAB);m=cv2.imread(f'st/out/{n}-mask.png',0)>127;e=cv2.erode(m.astype(np.uint8),np.ones((7,7),np.uint8))>0;s=e&(np.hypot(L[...,1]-1,L[...,2]-7)>6)
    if b: z=np.zeros_like(s);z[int(b[1]*1024):int(b[3]*1024),int(b[0]*1024):int(b[2]*1024)]=1;s&=z
    c=main(L[s]);w=np.clip((np.hypot(L[...,1]-1,L[...,2]-7)-3)/6,0,1)*cv2.GaussianBlur(m.astype(np.float32),(0,0),1.2);f=np.clip(np.hypot(L[...,1],L[...,2])/np.hypot(c[1],c[2]),0,1.3)*w*np.clip((74-L[...,0])/8,0,1)
    for q in(1,2): L[...,q]+=(t[q]-c[q])*k*f
    o=(cv2.cvtColor(L,cv2.COLOR_LAB2BGR)*255).clip(0,255).round().astype(np.uint8);L2=cv2.cvtColor(o.astype(np.float32)/255,cv2.COLOR_BGR2LAB);c2=main(L2[s]);y=np.array(t);z=y.copy();z[0]=c2[0]
    p=O+f'still-fix1-{n}.png';cv2.imwrite(p,o,[cv2.IMWRITE_PNG_COMPRESSION,9]);cv2.imwrite(p[:-3]+'webp',cv2.resize(o,(512,512),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_WEBP_QUALITY,90])
    g=json.load(open(f'st/out/{n}.json'));R[n]=dict(g,lab=[round(float(v),1) for v in c2],lab_listing=list(t),de00_lightness_matched=round(float(de00(c2,z)),1));print(n,R[n]['de00_lightness_matched'])
json.dump(R,open('stills-gate.json','w'))
