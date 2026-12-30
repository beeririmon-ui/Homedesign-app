from m1d import *
def fin():
  k=lambda pts:[(x*1776/1933,770+(y-826)*760/820) for x,y in pts]
  back('h5.png',(0,770,1776,1530),'mb1-bed-1.png','h6.png',[(-60,1070),(130,1070),(230,1050),(300,960),(470,915),(600,858),(850,846),(905,856),(960,856),(1100,850),(1400,880),(1590,905),(1665,940),(1700,1040),(1745,1088),(1590,1165),(1600,1290),(1640,1345),(1700,1600),(-60,1600)],f=10)
  A=rd('h6.png').astype(np.float32)
  # 9 sill vase: the rim line goes, the edge is refilled from both sides
  vm=grab(rd('h6.png'),(445,625,575,800),[(490,680),(530,680),(535,740),(495,740)],'sv.png');ring=cv2.dilate(vm,np.ones((9,9)))&~cv2.erode(vm,np.ones((5,5)));ring[776:]=0
  A=cv2.inpaint(A.clip(0,255).astype(np.uint8),ring,3,cv2.INPAINT_TELEA).astype(np.float32);cv2.imwrite(S+'sv.jpg',np.hstack([cv2.resize(A[600:820,420:600],None,fx=3,fy=3),cv2.resize(cv2.merge([vm]*3)[600:820,420:600],None,fx=3,fy=3)]))
  # 13 tone step above the left lamp: one long soft fall-off up to the beam instead of a line
  L=cv2.GaussianBlur(A,(0,0),7).mean(2);g_=np.ones((H,W),np.float32);yy=np.arange(H,dtype=np.float32)
  for x in range(925,1200):
    top=int(np.interp(x,[925,996,1122,1200],[74,64,112,60]));ln=int(np.interp(x,[925,1090,1200],[180,142,116]));lo=ln+45
    if top+8>=lo: continue
    t=np.clip((yy[top:lo]-top)/(lo-top),0,1);t=t*t*(3-2*t);hi=L[lo,x];tp=max(L[min(top+14,lo),x],hi*.62);fade=np.clip((1200-x)/90,0,1);g_[top:lo,x]=1+(np.clip((tp+(hi-tp)*t)/L[top:lo,x],.7,1.9)-1)*fade
  k=cv2.GaussianBlur(poly([(927,72),(996,64),(1122,112),(1200,62),(1200,240),(927,240)]),(0,0),1.5).astype(np.float32)/255;g_=cv2.GaussianBlur(g_,(0,0),3);A*=(1+(g_-1)*k)[...,None]
  return A
if __name__=='__main__':
  A=fin().clip(0,255).astype(np.uint8);cv2.imwrite(S+'h7.png',A);cv2.imwrite(S+'v.jpg',cv2.resize(A,(1700,956)));cv2.imwrite(S+'w.jpg',cv2.resize(A[40:340,850:1250],None,fx=2.5,fy=2.5))
