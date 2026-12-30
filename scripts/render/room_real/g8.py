from g5 import *
from geo import P as PR,Y,H,F
u=cv2.resize(cv2.imread(S+'mb1-u2.png'),(2720,1530),interpolation=cv2.INTER_CUBIC);a0=cv2.imread(R+'assets/renders/room-whole-boho-master-2026-12-30/mb0--v2.png')
def rgba(n): q=cv2.imread(S+n,-1);return q[...,:3].astype(np.float32),q[...,3].astype(np.float32)/255
def clean(al,k=9): m=(al>.5).astype(np.uint8);m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((15,15)));m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((k,k)));n,l,s,_=cv2.connectedComponentsWithStats(m);return (l==1+s[1:,4].argmax()).astype(np.float32)
def put(img,c,al,M,tone):
  h,w=img.shape[:2];f=cv2.WARP_INVERSE_MAP if 0 else 0
  z=np.sqrt(abs(np.linalg.det(M[:2,:2])));c=cv2.GaussianBlur(c,(0,0),max(.1,.45/z));al=cv2.GaussianBlur(al,(0,0),max(.1,.45/z))
  g=cv2.warpPerspective(c,M,(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE);m=cv2.warpPerspective(al,M,(w,h),flags=cv2.INTER_LINEAR)[...,None]
  return (img*(1-m)+np.clip(g*tone,0,255)*m).astype(np.uint8)
def T3(s,cx,by,w,h,anchor=.5): return np.array([[s,0,cx-s*w*anchor],[0,s,by-s*h],[0,0,1]],np.float32)
def collage():
  c,al=rgba('cut-plat.png');al=clean(al,3);h,w=al.shape;src=np.float32([[0,0],[w,0],[w,h],[0,h]])
  # wall centre of the plate from MB0, 40 cm
  zc=1.05-(445-.46*H)*(21.05-Y)/F;print('centre height',zc);r=.2
  q=[(-.7-r,Y,zc+r),(-.7+r,Y,zc+r),(-.7+r,Y,zc-r),(-.7-r,Y,zc-r)]
  # remove the old plates: fill with the wall
  def wipe(img,cen,ax):
    m=np.zeros(img.shape[:2],np.uint8);cv2.ellipse(m,cen,ax,0,0,360,255,-1);return cv2.inpaint(img,m,5,cv2.INPAINT_TELEA)
  A=wipe(a0,(1365,447),(130,132));A=put(A,c,al,cv2.getPerspectiveTransform(src,np.float32([PR('mb0',p) for p in q])),np.float32([.72,.82,.9]))
  cen=PR('mb1',(-.7,Y,zc));print('mb1 plate',cen);B=wipe(u,(1392,425),(98,116));B=put(B,c,al,cv2.getPerspectiveTransform(src,np.float32([PR('mb1',p) for p in q])),np.float32([.7,.8,.88]))
  c,al=rgba('cut-pouf.png');hsv=cv2.cvtColor(c.astype(np.uint8),cv2.COLOR_BGR2HSV);al=clean(np.where((np.arange(al.shape[0])[:,None]<al.shape[0]*.5),al,al*(hsv[...,1]>60)),9);ys,xs=np.where(al>0);c=c[ys.min():ys.max()+1,xs.min():xs.max()+1];al=al[ys.min():ys.max()+1,xs.min():xs.max()+1]
  m=np.zeros(B.shape[:2],np.uint8);cv2.fillPoly(m,[np.int32([(1600,1200),(1625,1385),(1818,1452),(2020,1380),(2030,1190),(1830,1090)])],255);B=cv2.inpaint(B,m,7,cv2.INPAINT_TELEA);h,w=al.shape;s=452/w;B=put(B,c,al,T3(s,1818,1446,w,h,.487),np.float32([.72,.8,.86]))
  c,al=rgba('cut-sill.png');al[int(al.shape[0]*.88):,:]*=0;hh=int(al.shape[0]*.88)
  c2,a2=rgba('cut-sill.png');al=clean(a2,25);h,w=al.shape
  col=[np.where(al[y]>0)[0] for y in range(h)]
  for y in range(int(h*.86),h):  # base: keep the vase's own width, without the books
    lo,hi=col[int(h*.85)][[0,-1]];t=(y-h*.85)/(h*.15);al[y]=0;al[y,int(lo+8*t):int(hi-8*t)]=1
  m=np.zeros(B.shape[:2],np.uint8);cv2.rectangle(m,(470,628),(560,776),255,-1);B=cv2.inpaint(B,m,4,cv2.INPAINT_TELEA)
  s=133/h;B=put(B,c2,al,T3(s,514,774,w,h),np.float32([.80,.80,.80]))
  v=cv2.imread(S+'ref/nv-2.img');h,w=v.shape[:2];gm=np.zeros((h,w),np.uint8);cv2.grabCut(v,gm,(int(w*.36),int(h*.33),int(w*.27),int(h*.535)),np.zeros((1,65)),np.zeros((1,65)),6,cv2.GC_INIT_WITH_RECT)
  al=clean(((gm==1)|(gm==3)).astype(np.float32),9);ys,xs=np.where(al>0);c=v[ys.min():ys.max()+1,xs.min():xs.max()+1].astype(np.float32);al=al[ys.min():ys.max()+1,xs.min():xs.max()+1];h,w=al.shape
  m=np.zeros(B.shape[:2],np.uint8);cv2.rectangle(m,(905,705),(1012,822),255,-1);B=cv2.inpaint(B,m,5,cv2.INPAINT_TELEA);B=put(B,c,al,T3(120/h,975,826,w,h),np.float32([.8,.84,.88]))
  cv2.imwrite(S+'col0.png',A);cv2.imwrite(S+'col1.png',B)
Q={
'pl0':('col0.png',(805,130,1925,760),"the round wall plate of braided corn husk","It hangs flat on the niche wall, seen straight on. The edge of the window-shaped sun patch on the wall crosses it without a break: the part in the patch is in warm sun, the rest in soft shade, the braid throws tiny shadows. Thin soft shadow along its lower right rim. The plaster around it is even, without a smear."),
'pl1':('col1.png',(1080,240,1720,600),"the round wall plate of braided corn husk, seen at an angle as a narrow ellipse","It hangs flat on the niche wall and keeps exactly this ellipse. The window-shaped sun patches of the wall cross it without a break: warm sun where the patch passes, soft shade elsewhere, the braid throws tiny shadows. Thin soft shadow along its right rim. The plaster around it is even, without a smear."),
'pf1':('col1.png',(1440,1000,2240,1450),"the square leather pouf","It keeps exactly this shape, size, stitching and seams. It stands on the floor boards in front of the bed, its bottom pressed a little on the boards with a narrow dark contact line all along. Warm sun from the window at the left falls on its left side and part of its top in the same patches as on the floor; its right side is in warm soft shade; soft shadow on the boards to the right. Any trace of an older pouf around it is gone."),
'lt1':('col1.png',(780,600,1180,825+13),"the tall cream vase with fine horizontal ribs","It keeps exactly this shape and size and stands on the flat wooden tray on the dark bedside table, with the small shallow cream dish beside it at the right; nothing else is on the tray. Warm light from the window at the left on its left side, soft shade on its right, a small dark contact line, soft shadow to the right on the tray and wall. The plaster wall behind it is clean and even."),
'sl1':('col1.png',(260,560,740,830),"the matt white clay vase on the sill","It keeps exactly this shape, size and place. The bright window is behind it: a soft light rim along its edges, its room side in gentle grey shade. It stands on the sill board with a small dark contact line and a soft shadow over the board toward the room. The window frame and glass behind it are clean and whole."),
}
def uni():
  k,n=sys.argv[2:4];f,box,what,how=Q[k];i=cropto(S+f,box,f'in-{k}.png')
  call(f'c-{k}-{n}',[i],f"Edit image 1, a detail of a bedroom photo. {what[0].upper()+what[1:]} was cut out and pasted in. Make it belong to the photo: redraw it at exactly the same place, size, outline and pattern, lit by this room. {how} Everything else stays exactly as it is, same framing. One real photograph: no cut edge, no halo, nothing floating, nothing added, no text.")
if __name__=='__main__': globals()[sys.argv[1]]()
