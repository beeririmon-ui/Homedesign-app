"""cut the products out of their listing photos (scratch only)"""
from lib import *
J={'sc15':('sc15-5',(15,220,378,830)),'sc91':('sc91-4',(120,60,900,850)),'wahy':('wahy-2',None),'wst4':('wst4-0',(330,480,1600,1400)),'cfray':('cfray-0',(100,230,720,620)),'cjute':('cjute-0',(300,300,1600,1720)),'nvwa':('nvwa-1',None),'cacl':('cacl-6',(230,280,590,600)),'cate':('cate-2',None),'cateT':('cate-0',(400,300,1600,1500)),
'pokn':('pokn-1',None),'pora':('pora-0',(0,50,538,455)),'plta':('plta-1',(140,100,680,780)),'plno':('plno-6',None),'sitx':('sitx-4',(200,40,600,650)),'diwo':('diwo-4',None),'disu':('disu-0',(210,60,620,420)),'disuS':('disu-0',(210,400,620,620)),'trlo':('trlo-5',(215,420,625,640))}
if __name__=='__main__':
  C={}
  for k,(f,b) in J.items(): i=rd(f'ref/{f}.img');C[k]=i[b[1]:b[3],b[0]:b[2]] if b else i
  P=dict(zip(C,isnets(list(C.values()))));T=[]
  for k,c in C.items():
    a=np.clip((P[k]-.3)/.4,0,1)
    if k=='cjute': a=np.zeros(c.shape[:2],np.uint8);cv2.fillPoly(a,[np.int32(np.array([(172,180),(300,196),(440,196),(580,186),(708,165),(690,300),(672,420),(690,560),(722,678),(600,664),(440,658),(280,664),(128,674),(160,560),(182,420),(188,300)])*2.4-[300,300])],1);a=cv2.GaussianBlur(np.float32(a),(0,0),2)
    if k=='sc15': a=np.float32(c.min(2)<232);a=cv2.morphologyEx(a,cv2.MORPH_CLOSE,np.ones((9,9)));a=cv2.GaussianBlur(a,(0,0),1)
    if k=='pora': m=np.uint8(c.max(2)<75)*255;c=cv2.inpaint(c,cv2.dilate(m,np.ones((5,5))),5,cv2.INPAINT_TELEA)
    cv2.imwrite(S+f'cut-{k}.png',np.dstack([c,np.uint8(a*255)]));q=np.uint8(c*a[...,None]+np.float32([255,0,255])*(1-a[...,None]));z=300/max(q.shape[:2]);q=cv2.resize(q,None,fx=z,fy=z,interpolation=3);cv2.putText(q,k,(4,20),0,.7,(0,0,255),2);T.append(q)
  show('c.jpg',*T,cols=7)
