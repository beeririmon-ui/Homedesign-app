"""the green blanket (whole outline, weave, sun) brought to the linen tone: only the rough paste the model gets to redraw"""
from b3 import *
def rough():
  g=layers('mb0','throw','green');l=layers('mb0','throw','linen');G_=LAB(g['object'][...,:3]);N=LAB(l['object'][...,:3]);ag=g['object'][...,3]/255;al=l['object'][...,3]/255
  ok=(ag>.98)&(al>.98)&(xx>760)&(xx<1700)&(yy>1080)&(yy<1290);x=G_[...,0][ok];q=np.linspace(1,99,40);out=G_.copy()
  gl=np.percentile(x,q)
  for i in range(3):
    nl=[N[...,i][ok&(np.abs(G_[...,0]-t)<2.5)] for t in gl];y=np.array([np.median(t) for t in nl])
    if i==0: y=np.maximum.accumulate(y)
    out[...,i]=np.interp(G_[...,0],gl,cv2.GaussianBlur(np.float32(y).reshape(1,-1),(0,0),2,borderType=cv2.BORDER_REPLICATE).ravel());print(i,y[::6].round(1))
  tx=N[...,0]
  o=np.dstack([BGR(out),ag*255]);o[ag==0]=0;return dict(object=o,dark=l['dark'])
if __name__=='__main__':
  L=rough();im=over(comp('mb0',{},off=('throw','cushions','pouf')),L);im=over(over(im,layers('mb0','cushions','avocado')),layers('mb0','pouf','cognac'));wr('rough.png',im)
  show('r1.jpg',im,fr(S+'lin.png'),box=(380,1000,1220,1472),z=1.6,cols=1)
