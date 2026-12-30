import os,sys; W=__import__('os').environ.get('W68','/tmp/claude-0/s/413234451779/scratchpad/walls-stills/'); os.environ['W_STILLS30']=W+'st/'; sys.path.insert(0,'/home/user/homedesign-app/scripts/render/stills30')
import numpy as np,cv2,flat
SRC={'patina-set':'patina-set-t3','green-cruet-set':'green-cruet-set-t3','plaid-green':'plaid-green-t2','ring-board':'ring-board-t2','curtain-diamond':'curtain-diamond','hyacinth-round-bin':'hyacinth-round-bin-t3','x-tassel-curtain':'x-tassel-curtain'}
K={'plaid-green':dict(fill=.67)}
def pre(i):
    im=cv2.imread(W+f'raw/{SRC[i]}.png'); p=W+f'st/raw/{i}.png'
    if 1:
        m=(cv2.imread(W+f'st/{SRC[i]}-m.png',0)>127).astype(np.uint8); w=im.shape[1]
        if i=='green-cruet-set': m[:,int(.485*w):]=0; ys,xs=np.nonzero(m); top=ys.min(); m[:top+int(.056*w)]=0      # the cork stays
        a=cv2.GaussianBlur(cv2.erode(m,np.ones((3,3),np.uint8)).astype(np.float32),(0,0),1.)[...,None]; L=cv2.cvtColor(np.float32(im)/255,cv2.COLOR_BGR2LAB); q=L.copy()
        if i=='patina-set': q[...,1]=1+(q[...,1]-1)*.62; q[...,2]*=.68; q[...,0]=q[...,0]*1.0-1
        if i=='green-cruet-set': q[...,2]=q[...,2]*.55; q[...,1]=q[...,1]*.8+.4; q[...,0]+=1.5
        if i=='plaid-green': q[...,1]*=.86; q[...,2]*=.84; q[...,0]=q[...,0]*.97+3
        if i=='ring-board': q=L*np.float32([1.09,.95,.94])
        if i=='hyacinth-round-bin': q=L*np.float32([1.06,.8,.84])
        if i in('curtain-diamond','x-tassel-curtain'): q[...,1]+=1.; q[...,2]+=1.8; q[...,0]-=2
        im=np.clip(cv2.cvtColor(L*(1-a)+q*a,cv2.COLOR_LAB2BGR)*255+.5,0,255).astype(np.uint8)
    cv2.imwrite(p,im); import shutil,time; time.sleep(.05); shutil.copyfile(W+f'st/{SRC[i]}-m.png',W+f'st/seg/m_{i}.png'); os.utime(W+f'st/seg/m_{i}.png')
if __name__=='__main__':
    for i in sys.argv[1:] or SRC: pre(i); flat.run(i,**K.get(i,{}))
