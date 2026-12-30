from m0b import *
def poly(p): m=np.zeros((H,W),np.uint8);cv2.fillPoly(m,[np.int32(p)],255);return m
def fix():
  A=rd('u0.png').astype(np.float32);p=rd('p3.png').astype(np.float32);yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
  # the arches of tufts on the turned strip go back in
  s=poly([(812,1030),(850,1000),(915,985),(1080,976),(1360,984),(1700,982),(1820,980),(1905,1000),(1950,1040),(1985,1062),(1840,1028),(1550,1022),(1360,1026),(1060,1016),(900,1012),(790,1052)])
  m=cv2.GaussianBlur(s,(0,0),3).astype(np.float32)[...,None]/255;g_=A[985:1010,1100:1700].mean((0,1))/p[985:1010,1100:1700].mean((0,1));A=A*(1-m)+np.clip(p*np.clip(g_,.93,1.07),0,255)*m
  # pole: the sliver of the old pouf beside it goes; the table's shadow runs on past the pole
  A[985:1262,2359:2384]=A[985:1262,2384:2409][:,::-1]
  w=poly([(2357,985),(2720,985),(2720,1258),(2644,1256),(2560,1256),(2357,1256)])
  L=cv2.GaussianBlur(A,(0,0),8).mean(2);edge=np.interp(yy[:,0],[1000,1060,1256],[1.,.86,.66]);r=1-(1-edge[:,None])*np.clip((2590-xx)/230,0,1)**1.3
  k=cv2.GaussianBlur(w,(0,0),2).astype(np.float32)/255;A*=(1+(r-1)*k)[...,None];return A
def corner(n):
  cv2.imwrite(S+'u1.png',fix().clip(0,255).astype(np.uint8));i=crop('u1.png',(1900,915,2720,1530),'in-m0k.png')
  call('mb0-corner-'+n,[i],"Edit image 1, the lower right corner of a bedroom photo. Clean it up as one real photograph; every object keeps exactly its place, size, outline and pattern. "
  "WALL behind the round wooden lamp pole: one even warm-grey clay plaster; the soft slanted shadow that starts at the bedside table runs on behind the pole to the right and fades out gently; no straight edge or step beside the pole. The pole is straight and evenly round, its light wooden foot is hidden behind the pouf. The corner of the room is a soft vertical line, with a low dark skirting line where wall meets floor. "
  "POUF: large square cognac leather pouf with white seams; keep its full large size: it reaches almost to the bottom edge of the picture and its right side almost touches the basket. Clean top back edge without straw fibres on it; natural warm cognac brown leather, soft low sun on its top left, its side in soft warm shade, narrow dark contact line on the boards. "
  "BASKET at the right edge: plaited seagrass belly basket with thin rope handles, cut by the picture edge, natural round outline, behind the pouf, standing on the dark boards. "
  "The green blanket, the duvet, the bedside table and the two candlesticks stay exactly as they are. Nothing added, no cut edge, no halo, no outline, no text.",ar='4:3')
if __name__=='__main__': corner('1')
