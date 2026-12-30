import sys,cv2,json,numpy as np;sys.path.insert(0,'/home/user/homedesign-app/scripts/render/room_whole_b1');from mk import *
from PIL import Image,ImageDraw,ImageFont;import glob
O='/home/user/homedesign-app/assets/renders/room-whole-b1-2026-12-30/';F=glob.glob('/usr/share/fonts/**/*Bold*.ttf',recursive=True)[0]
N={'living':('boho-living-room','living-room'),'mb0':('mediterranean-master','master'),'mb1':('mediterranean-master-mb1','master-mb1'),'b2':('mediterranean-bath','bath'),'b1':('mediterranean-bath-b1','bath-b1')}
def lab(im,t,h=44):
    c=Image.new('RGB',(im.shape[1],im.shape[0]+h),(18,18,18));c.paste(Image.fromarray(im[...,::-1]),(0,h));ImageDraw.Draw(c).text((12,8),t,fill=(240,240,240),font=ImageFont.truetype(F,24));return np.array(c)[...,::-1]
Z={'living':[('left sconce, frames',1130,440,680,420),('right sconce, wall decor',1980,420,560,420),('plant, basket',620,600,480,740),('cushions, throws, runner, table',1130,860,1100,660),('rug, sun',300,1230,1000,300),('blind, pendant',180,60,560,560)],
'mb0':[('sill vase, curtain',160,640,420,420),('left lamp, clay jar, tray set',600,420,680,640),('right vase, lamp, pitcher set',1540,420,680,640),('cushion',1140,740,560,320),('throw',520,1000,1640,530),('rack, tree',2300,700,420,830)],
'mb1':[('sill vase, curtain',240,600,680,340),('left lamp, clay jar, tray set',880,320,560,580),('right vase, lamp',1540,280,680,360),('pitcher set, cushion',1100,680,900,320),('throw',600,900,1000,600),('lamp foot, rack, tree',2000,940,720,560)],
'b2':[('soap bottles',400,640,340,260),('curtain, rail',820,100,420,700),('left lamp, ladder, towel',1160,280,360,960),('washbasin set, hand towel',1960,740,660,660),('right lamp',2200,140,420,440),('mat, plant',820,1330,540,200)],
'b1':[('cup, pots',340,680,740,360),('wall lamp',1060,340,340,460),('paper stand, brush, plant',960,900,560,620),('curtain',1480,260,440,1140),('mat',1280,1310,540,220),('slab lamp, bottles, mirror',1960,260,640,680),('basket, ladder, towel',1780,760,560,760)]}
for k,(n,o) in N.items():
    a=tofinal(cv2.imread(f'w-{k}-final.png'));cv2.imwrite(O+n+'.png',a,[cv2.IMWRITE_PNG_COMPRESSION,9]);b=cv2.resize(cv2.imread(o+'-before.png'),(2720,1530),interpolation=3)
    q=lambda i:cv2.resize(i,(1600,900),interpolation=3);cv2.imwrite(O+f'before-after-{n}.jpg',np.vstack([lab(q(b),'BEFORE - site today'),lab(q(a),'AFTER - '+n)]),[1,88])
    row=[]
    for t,x,y,w,h in Z[k]:
        w=min(w,2720-x);h=min(h,1530-y);z=lambda i:cv2.resize(i[y:y+h,x:x+w],None,fx=2,fy=2,interpolation=3);row.append(np.hstack([lab(z(b),'before: '+t),lab(z(a),'after x2: '+t)]))
    W=max(r.shape[1] for r in row);cv2.imwrite(O+f'x2-{n}.jpg',np.vstack([cv2.copyMakeBorder(r,0,8,0,W-r.shape[1],0) for r in row]),[1,82])
    g=a.min(2);print(n,'burnt share now %.4f before %.4f'%((g>=253).mean(),(b.min(2)>=253).mean()))
