from lib import *
a=cv2.imread(SRC+'mb0.png');b=cv2.imread(SRC+'mb1.png')
def soft(poly,s=8):
  m=np.zeros((H,W),np.uint8);cv2.fillPoly(m,[np.int32(poly)],255);return cv2.GaussianBlur(m,(0,0),s).astype(np.float32)[...,None]/255
def rgba(n): q=cv2.imread(S+n,-1);return q[...,:3].astype(np.float32),q[...,3].astype(np.float32)/255
def clean(al,k=9): m=(al>.5).astype(np.uint8);m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((15,15)));m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((k,k)));n,l,s,_=cv2.connectedComponentsWithStats(m);return (l==1+s[1:,4].argmax()).astype(np.float32)
def put(img,c,al,M,tone):
  z=np.sqrt(abs(np.linalg.det(M[:2,:2])));c=cv2.GaussianBlur(c.astype(np.float32),(0,0),max(.1,.45/z));al=cv2.GaussianBlur(al.astype(np.float32),(0,0),max(.1,.45/z))
  q=cv2.warpPerspective(c,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE);m=cv2.warpPerspective(al,M,(W,H))[...,None]
  return img*(1-m)+np.clip(q*tone,0,255)*m
def T3(s,cx,by,w,h,anchor=.5): return np.array([[s,0,cx-s*w*anchor],[0,s,by-s*h],[0,0,1]],np.float32)
def niche(a):
  bb=b.copy();m=np.zeros((H,W),np.uint8);cv2.ellipse(m,(1385,430),(84,100),0,0,360,255,-1);bb=cv2.inpaint(bb,m,9,cv2.INPAINT_TELEA)
  q=[(-1.6,Y,1.0),(.25,Y,1.0),(.25,Y,2.3),(-1.6,Y,2.3)]
  M=cv2.getPerspectiveTransform(np.float32([P('mb1',p) for p in q]),np.float32([P('mb0',p) for p in q]));w=cv2.warpPerspective(bb,M,(W,H),flags=cv2.INTER_CUBIC).astype(np.float32)
  A=a.astype(np.float32);sl=(slice(150,330),slice(1100,1300));w=np.clip(w*(A[sl].reshape(-1,3).mean(0)/w[sl].reshape(-1,3).mean(0)),0,255)
  arch=[(900,650),(905,560),(935,430),(1000,300),(1090,190),(1220,110),(1365,85),(1500,110),(1620,190),(1710,300),(1775,430),(1810,560),(1815,650)]
  m=soft(arch,14);A=A*(1-m)+w*m
  hb=[(925,668),(1800,668),(1800,745),(1690,745),(1560,735),(1370,760),(1000,745),(925,750)]
  wh=w*1.0;m=soft(hb,8);A=A*(1-m)+wh*m
  lum=cv2.GaussianBlur(A.mean(2),(0,0),4);L=np.clip(lum/125,.6,1.05)[...,None]
  c,al=rgba('cut-plat.png');al=clean(al,3);h,wd=al.shape;zc=1.05-(445-.46*H)*(21.05-Y)/F;r=.2
  q=[(-.7-r,Y,zc+r),(-.7+r,Y,zc+r),(-.7+r,Y,zc-r),(-.7-r,Y,zc-r)]
  MM=cv2.getPerspectiveTransform(np.float32([[0,0],[wd,0],[wd,h],[0,h]]),np.float32([P('mb0',p) for p in q]))
  X=put(A,c,al,MM,np.float32([.74,.83,.9]));mk=cv2.warpPerspective(al,MM,(W,H))[...,None];return np.clip(X*(1-mk)+X*L*mk,0,255)
def lamps(a):
  A=a.astype(np.float32)
  for box in((590,545,780,725),(1945,555,2130,730)):
    x0,y0,x1,y1=box;t=cv2.inpaint(A.astype(np.uint8),(lambda m:(cv2.rectangle(m,(x0,y0),(x1,y1),255,-1),m)[1])(np.zeros((H,W),np.uint8)),7,cv2.INPAINT_TELEA);A=t.astype(np.float32)
  v=cv2.imread(S+'ref/sconce-0.img');h,w=v.shape[:2];gm=np.zeros((h,w),np.uint8);k=h/250*1.0
  cv2.grabCut(v,gm,(int(w*.19),int(h*.2),int(w*.67),int(h*.63)),np.zeros((1,65)),np.zeros((1,65)),7,cv2.GC_INIT_WITH_RECT)
  al=clean(((gm==1)|(gm==3)).astype(np.float32),5);cv2.imwrite(S+'cut-lamp.png',np.dstack([v,(al*255).astype(np.uint8)]))
  M=np.eye(3,dtype=np.float32);k=.265;t=np.float32([.86,.92,.97])
  A=put(A,v,al,np.float32([[k,0,1997-350*k],[0,k,604-385*k],[0,0,1]]),t);A=put(A,v,al,np.float32([[-k,0,738+350*k],[0,k,604-385*k],[0,0,1]]),t);return A
