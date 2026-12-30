"""Deliver the five pictures, before/after sheets and one x2 sheet per frame."""
import cv2,numpy as np
S='/tmp/claude-0/s/413234451779/scratchpad/';G=S+'gal/shots/';O='/home/user/homedesign-app/assets/renders/room-whole-b2-2026-12-30/'
N={'d1':('warm-modern-dining','dining'),'d2':('warm-modern-dining-d2','dining-d2'),'dj':('japandi-dining-d2','dining-d2--japandi'),'b1':('modern-country-bath-b1','bath-b1--modern-country'),'mb0':('nordic-master','master--nordic')}
Z={'d1':[(560,560,560,360,'table'),(1360,220,560,360,'shelf, lamp'),(1580,520,560,360,'counter left'),(2160,300,560,360,'mugs, jar'),(660,60,560,360,'pendant'),(1040,580,560,480,'floor vase')],
'd2':[(320,220,560,360,'shelf, lamp'),(620,500,560,360,'counter left'),(1180,380,560,380,'counter right'),(1780,300,560,460,'niche'),(2200,460,400,360,'tea towels'),(0,580,560,560,'table, floor vase')],
'dj':[(400,60,560,400,'lamp, jar'),(560,500,560,300,'counter left'),(1160,560,560,220,'counter right'),(1780,380,460,400,'niche'),(2220,480,300,260,'tea towels'),(0,840,560,560,'table, bench')],
'b1':[(620,680,560,220,'ledge'),(1060,1020,900,480,'floor'),(1120,220,300,300,'wall lamp'),(2360,120,300,320,'vanity lamp'),(1900,1180,320,220,'pump bottles'),(2140,660,580,760,'ladder, towels')],
'mb0':[(560,480,560,560,'left table, lamp'),(1000,760,620,300,'pillows, cushion'),(1840,480,560,560,'right table, lamp'),(2140,560,580,900,'corner'),(500,1000,700,420,'blanket, duvet'),(320,0,300,560,'curtain')]}
def t(i,s,h=44):
    c=np.full((i.shape[0]+h,i.shape[1],3),18,np.uint8);c[h:]=i;cv2.putText(c,s,(12,31),0,.85,(240,240,240),2,cv2.LINE_AA);return c
def pad(i,h,w=None): return cv2.copyMakeBorder(i,0,h-i.shape[0],0,(w or i.shape[1])-i.shape[1]+12,cv2.BORDER_CONSTANT,value=(18,18,18))
for k,(n,g) in N.items():
    im=cv2.imread(S+f'rwb2/{k}-f.png');assert im.shape==(1530,2720,3);cv2.imwrite(O+n+'.png',im)
    b=cv2.imread(G+g+'.jpg');w=lambda i:cv2.resize(i,(1600,900),interpolation=3)
    cv2.imwrite(O+f'before-after-{n}.jpg',np.vstack([t(w(b),f'BEFORE - site today ({n})'),t(w(im),f'AFTER ({n})')]),[1,90])
    B=cv2.resize(b,(2720,1530),interpolation=cv2.INTER_CUBIC);rows=[]
    for x,y,ww,hh,s in Z[k]:
        c=[t(cv2.resize(i[y:y+hh,x:x+ww],None,fx=2,fy=2,interpolation=3),p+s) for i,p in((B,'before: '),(im,'after: '))];rows.append(c)
    W=max(q.shape[1] for c in rows for q in c);cv2.imwrite(O+f"x2-{n}.jpg",np.vstack([np.hstack([pad(q,q.shape[0],W) for q in c]) for c in rows]),[1,86])
