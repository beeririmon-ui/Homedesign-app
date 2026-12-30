from final import *
def candles():
  A=rd('e1.png').astype(np.float32);p3=rd('p3.png')
  # wipe: wall above the table edge from beside, table top from its own clean strip
  old=A.copy();hole=np.zeros((H,W),np.uint8)
  for cx,by in((1830,911),(1930,919)): cv2.ellipse(hole,(cx,by-10),(43,13),0,0,360,255,-1);cv2.rectangle(hole,(cx-16,by-54),(cx+16,by-8),255,-1);cv2.fillPoly(hole,[np.int32([(cx+8,by-26),(cx+50,by-58),(cx+54,by-28),(cx+20,by-8)])],255)
  A=cv2.inpaint(A.clip(0,255).astype(np.uint8),hole,5,cv2.INPAINT_TELEA).astype(np.float32)
  mc=grab(p3,(1955,930,2070,1000),[(1975,982),(2025,982),(2008,958),(2006,945),(1994,945),(1992,958)],'cc.png');x0,y0,x1,y1=bbx(mc);sc=.98*.97
  for cx,by in((1846,911),(1946,920)):
    s=sc;A=put(A,p3.astype(np.float32),cv2.GaussianBlur(mc,(0,0),.8).astype(np.float32)/255,np.float32([[s*.95,0,cx-s*.95*(x0+x1)/2],[0,s,by-s*y1],[0,0,1]]),np.float32([1,1,1]))
  cv2.imwrite(S+'e2.png',A.clip(0,255).astype(np.uint8));i=crop('e2.png',(1720,770,2040,950),'in-m1cd.png')
  call('mb1-candles-1',[i],"Edit image 1, a detail of a bedroom photo: two aged bronze chamber candlesticks on a dark walnut bedside table. They were cut out and pasted in. Make them belong to the photo: redraw them at exactly the same place, size and outline, no candles. Each has a round shallow saucer with fine straight RIBS running from the centre to the rim, a cup with vertical flutes and a curled scroll handle to the right; aged dark bronze with small warm glints. Soft light from the left, narrow dark contact line and a small soft shadow to the right on the table top. The table top is clean dark walnut, the plaster wall behind is even. Everything else stays exactly as it is, same framing. One real photograph, no cut edge, no halo, no text.")
def done():
  back('e2.png',(1720,770,2040,950),'mb1-candles-1.png','e3.png',[(1784,850),(1850,836),(2006,840),(2012,905),(1995,926),(1900,930),(1784,918)],f=8)
  back('e3s.png',(850,680,1150,849),'mb1-tray-2.png','e4.png',[(862,790),(918,775),(918,690),(992,690),(1020,775),(1084,790),(1084,846),(862,846)],f=6);seam=rd('e4.png').astype(np.float32);o3=rd('e3.png').astype(np.float32);sm=cv2.GaussianBlur(poly([(872,700),(1082,700),(1082,846),(872,846)]),(0,0),4).astype(np.float32)[...,None]/255;cv2.imwrite(S+'e4.png',(o3*(1-sm)+seam*sm).clip(0,255).astype(np.uint8))
  A=rd('e4.png')
  # side wall at the right edge: the vertical streaks go, soft plaster stays
  f=A.astype(np.float32);g_=cv2.GaussianBlur(f[:,2640:],(0,0),16,borderType=cv2.BORDER_REFLECT);tx=f[100:400,2300:2420]-cv2.GaussianBlur(f[100:400,2300:2420],(0,0),10);tx=np.tile(np.vstack([tx,tx[::-1]]),(3,1,1))[:H,:80]
  m=cv2.GaussianBlur(poly([(2664,-20),(2760,-20),(2760,1560),(2706,1560),(2664,1380)]),(0,0),5).astype(np.float32)[:,2640:,None]/255;f[:,2640:]=f[:,2640:]*(1-m)+(g_+tx*.7)*m;A=f.clip(0,255).astype(np.uint8)
  l=cv2.cvtColor(A.astype(np.float32)/255,cv2.COLOR_BGR2LAB)
  # view 1 is a little pinker than view 0: one flat shift of the red-green axis, the pouf and window left out
  k=1-cv2.GaussianBlur(poly([(1600,1210),(1830,1062),(2055,1150),(2050,1345),(1822,1452),(1600,1345)]),(0,0),6).astype(np.float32)/255;lum=np.clip(l[...,0]/35,0,1);hot=np.clip((l[...,1]-40)/15,0,1);l[...,1]-=3.6*k*lum*(1-.6*hot)*np.clip((l[...,1]-1)/4,0,1)
  E=(cv2.cvtColor(l,cv2.COLOR_LAB2BGR).clip(0,1)*255).round().astype(np.uint8);return E,rd('e0.png')
def tray():
  i=crop('e3.png',(850,680,1150,849),'in-m1tr.png')
  call('mb1-tray-1',[i],"Edit image 1, a detail of a bedroom photo: a cream ribbed vase and a very small dish on a small low acacia wood tray on a dark walnut bedside table. The right end of the tray and the dish are damaged. Repair them at exactly the same place and size: TRAY: one simple flat rectangular tray with rounded corners and one thin low rim all round, warm acacia wood, in the perspective of the table; it ends just right of the dish, where it ends now, do not make it longer. DISH: small round shallow stoneware dish, 8.5 cm, straight low wall, matt cream glaze, thin raw brown rim line, no foot, standing flat on the tray right of the vase, same size as now. The vase stays exactly as it is, with a narrow contact shadow. The top edge of the cream duvet in front is one smooth soft line without a step. Everything else stays exactly as it is, same framing. One real photograph, no cut edge, no halo, no text.")
if __name__=='__main__':
  if len(sys.argv)>1: tray()
  else: candles()
