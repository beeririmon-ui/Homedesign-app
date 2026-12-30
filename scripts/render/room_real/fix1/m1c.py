from m1b import *
def two(gen='mb1-small-1.png'):
  back('h1.png',(800,600,1560,1027),gen,'h2.png',[(826,600),(1540,600),(1540,848),(1380,848),(1200,836),(1040,832),(950,848),(890,880),(826,900)],f=10)
  A=rd('h2.png').astype(np.float32);h=rd('h1.png').astype(np.float32)
  m=cv2.GaussianBlur(poly([(1190,690),(1500,690),(1512,858),(1380,850),(1190,836)]),(0,0),4).astype(np.float32)[...,None]/255;A=A*(1-m)+h*m
  # tray: its bare right end is 18 px too long
  yy,xx=np.mgrid[0:H,0:W].astype(np.float32);d=np.where(xx<1003,0,np.clip((1078-xx)/40,0,1)*18)*np.clip((yy-814)/5,0,1)*np.clip((852-yy)/6,0,1)
  return cv2.remap(A.clip(0,255).astype(np.uint8),(xx+d).astype(np.float32),yy,cv2.INTER_CUBIC)
if __name__=='__main__': 
  A=two();cv2.imwrite(S+'h3.png',A);crop('h3.png',(1140,640,1580,888),'in-m1cu.png');cv2.imwrite(S+'v.jpg',np.vstack([cv2.resize(A[600:1027,800:1560],(1300,730))]))
  if 0: call('mb1-cush-1',[S+'in-m1cu.png'],"Edit image 1, a detail of a photo of a bed: a small olive green linen cushion in front of two rust pillows. The green cushion was cut out and pasted in. It is seen from the side at an angle, so it looks short, almost square: keep it exactly so. Its left edge, its right edge, its two upper corners and its height stay exactly where they are now; do not widen it, the rust pillow stays visible on both sides of it. Only make it real: plain dark olive linen with a fine grain and a few soft creases, natural soft uneven edges, a light sun patch on its left and shade as now, its bottom sunk into the soft cream duvet which folds up a little round it, a soft dark contact line, a soft shadow on the rust pillow at its right. Remove the ragged green and white strip under the cushion: there the cream duvet meets the pillows in one clean soft line. The dark gap line on the right pillow is smooth cloth. Everything else stays exactly as it is, same framing. One real photograph, no cut edge, no halo, no text.")
