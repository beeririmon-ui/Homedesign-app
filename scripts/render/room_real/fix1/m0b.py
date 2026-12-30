from m0corner import *
rd=lambda n:cv2.imread(S+n)
def grab(im,rect,sure,out,it=7):
  """cut-out from a generated picture; rect and sure foreground polygon in picture pixels"""
  x0,y0,x1,y1=rect;gm=np.full((y1-y0,x1-x0),cv2.GC_PR_BGD,np.uint8);gm[6:-6,6:-6]=cv2.GC_PR_FGD
  p=np.zeros_like(gm);cv2.fillPoly(p,[np.int32(sure)-[x0,y0]],1);gm[p>0]=cv2.GC_FGD
  gm[:3]=gm[-3:]=cv2.GC_BGD;gm[:,:3]=gm[:,-3:]=cv2.GC_BGD;cv2.grabCut(im[y0:y1,x0:x1],gm,None,np.zeros((1,65)),np.zeros((1,65)),it,cv2.GC_INIT_WITH_MASK)
  m=np.zeros(im.shape[:2],np.uint8);m[y0:y1,x0:x1]=((gm==1)|(gm==3))*255;cv2.imwrite(S+out,np.dstack([im,m]));return m
def step1():
  back('col0.png',(560,120,2060,964),'mb0-mid-1.png','p1.png',[(585,150),(1890,150),(1890,945),(1600,945),(1580,1020),(1160,1020),(1140,945),(900,945),(860,900),(585,900)],f=26)
  back('p1.png',(1860,0,2720,1530),'mb0-right-1.png','p2.png',[(1905,-60),(2790,-60),(2790,1600),(2380,1600),(2360,1400),(2200,1190),(2090,1090),(1905,960)],f=26)
if __name__=='__main__':
  step1();import sys;sys.exit() if len(sys.argv)>1 else 0;G=rd('p2.png');k=1530/1400;ox=1860-793*k;f=lambda *a:[(ox+x*k,y*k) for x,y in a]
  m1=grab(G,(2195,1160,2670,1470),f((1130,1112),(1238,1090),(1380,1086),(1500,1130),(1500,1300),(1240,1310),(1232,1160)),'cg-pouf.png')
  m2=grab(G,(2455,1005,2720,1285),f((1375,1000),(1450,1015),(1520,1000),(1538,1070),(1520,1140),(1510,1100),(1380,1078),(1362,1060)),'cg-bk.png')
  v=G.copy();v[m1>0]=v[m1>0]//2+[0,100,0];v[m2>0]=v[m2>0]//2+[100,0,0];cv2.imwrite(S+'v.jpg',np.hstack([v[900:1530,1900:],G[900:1530,1900:]]));cv2.imwrite(S+'w.jpg',cv2.resize(G,(1600,900)))
