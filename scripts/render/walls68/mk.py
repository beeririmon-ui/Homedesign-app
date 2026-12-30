"""masks by GrabCut, seeded by hand polygons on the 700 px raw views; written where seg.py looks for them"""
import os,cv2,numpy as np
W=__import__('os').environ.get('W68','/tmp/claude-0/s/413234451779/scratchpad/walls-stills/')
def ps(*a): return [np.array(x,float) for x in a]
# rough outlines in 0-1000 of the raw
P={'patina-set-t3':ps([(200,205),(230,185),(430,185),(470,190),(515,200),(510,440),(490,470),(430,820),(330,840),(225,825),(140,430),(180,370),(255,315)],[(560,480),(640,460),(790,470),(810,510),(870,620),(820,820),(740,865),(620,860),(520,720),(505,640),(560,540)]),
'green-cruet-set-t3':ps([(190,215),(225,165),(340,165),(360,215),(440,280),(440,350),(395,390),(465,480),(455,850),(300,868),(115,850),(108,480),(225,340)],[(505,300),(590,288),(675,300),(675,850),(590,860),(505,850)],[(718,300),(805,288),(895,300),(892,850),(805,860),(718,850)]),
'plaid-green-t2':ps([(100,105),(280,170),(480,195),(700,170),(910,100),(870,500),(915,895),(700,890),(400,900),(80,900),(150,700),(165,500)]),
'ring-board-t2':ps([(290,140),(400,90),(470,120),(640,115),(700,170),(718,860),(680,905),(330,905),(283,860),(310,300)]),
'curtain-diamond':ps([(420,185),(935,325),(925,430),(680,815),(640,825),(90,640),(65,610),(85,500)]),
'hyacinth-round-bin-t3':ps([(245,140),(400,95),(620,95),(755,140),(745,300),(695,850),(600,905),(400,908),(310,850),(255,300)]),
'x-tassel-curtain':ps([(385,215),(935,345),(925,520),(690,785),(640,785),(80,600),(75,520),(70,450),(120,380)])}
for k,pl in P.items():
    im=cv2.imread(W+f'raw/{k}.png'); h,w=im.shape[:2]; m=np.zeros((h,w),np.uint8)
    for p in pl: cv2.fillPoly(m,[np.int32(p*w/1000)],1)
    L=cv2.cvtColor(np.float32(im)/255,cv2.COLOR_BGR2LAB); hp=np.abs(L[...,0]-cv2.GaussianBlur(L[...,0],(0,0),3)); tx=cv2.GaussianBlur(hp,(0,0),2.5)
    f=np.dstack([L[...,0]*1.5,128+4*L[...,1],np.clip(128+3*L[...,2]-40+0*tx,0,255)]).clip(0,255).astype(np.uint8)
    e=lambda n:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n))
    g=np.full((h,w),cv2.GC_BGD,np.uint8); g[cv2.dilate(m,e(31))>0]=cv2.GC_PR_BGD; g[m>0]=cv2.GC_PR_FGD; g[cv2.erode(m,e(45))>0]=cv2.GC_FGD
    cv2.grabCut(f,g,None,np.zeros((1,65)),np.zeros((1,65)),8,cv2.GC_INIT_WITH_MASK); q=((g==1)|(g==3)).astype(np.uint8); q=cv2.morphologyEx(q,cv2.MORPH_OPEN,e(5)); q=cv2.morphologyEx(q,cv2.MORPH_CLOSE,e(5))
    n,l,s,_=cv2.connectedComponentsWithStats(q); q=np.isin(l,[i for i in range(1,n) if s[i,4]>.02*s[1:,4].max()]).astype(np.uint8)
    if k=='curtain-diamond': q|=cv2.fillPoly(np.zeros_like(q),[np.int32(np.array([(425,192),(930,325),(925,425),(675,808),(640,820),(95,635),(75,605),(92,500)])*w/1000)],1)
    if k=='plaid-green-t2':
        b=np.zeros_like(q); b[int(.85*h):int(.895*h),int(.2*w):int(.8*w)]=1; q|=b; bg=(L[...,1]>-3)&(L[...,2]<16)&(L[...,0]>78); z=np.zeros_like(q); z[int(.5*h):,int(.83*w):]=1; q[(z>0)&bg]=0; q=cv2.morphologyEx(q,cv2.MORPH_OPEN,e(9))
    if k.startswith('green'):
        z=np.zeros_like(q); z[int(.17*h):int(.38*h),int(.345*w):int(.47*w)]=1; bgc=np.median(L[int(.1*h):int(.15*h),int(.45*w):int(.6*w)].reshape(-1,3),0); d=np.linalg.norm(L-bgc,axis=2); q[(z>0)&(d<11)]=0; q=cv2.morphologyEx(q,cv2.MORPH_OPEN,e(5))
    if k.startswith('patina'):
        bgc=np.median(L[int(.1*h):int(.15*h),int(.55*w):int(.7*w)].reshape(-1,3),0); d=np.linalg.norm(L-bgc,axis=2); z=np.zeros_like(q); z[int(.2*h):int(.45*h),int(.36*w):int(.49*w)]=1; q[(z>0)&(d<12)]=0; q=cv2.morphologyEx(q,cv2.MORPH_OPEN,e(5))
    if k.startswith('ring'):
        d=np.linalg.norm(L-L[int(.19*h),int(.312*w)],axis=2); z=np.zeros_like(q); z[int(.13*h):int(.25*h),int(.24*w):int(.38*w)]=1; q[(z>0)&(d<14)]=0
    cv2.imwrite(W+f'st/{k}-m.png',q*255); o=im.copy(); cv2.drawContours(o,cv2.findContours(q,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)[0],-1,(0,0,255),2); cv2.imwrite(W+f'v/m-{k}.png',o)
