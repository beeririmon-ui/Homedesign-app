"""before/after sheets and the x2 sheet."""
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
S='/tmp/claude-0/s/413234451779/scratchpad/';O='/home/user/homedesign-app/assets/renders/pilot-boho-master-2026-12-30/'
F=[__import__('glob').glob('/usr/share/fonts/**/*Bold*.ttf',recursive=True) or [None]][0][0]
def lab(im,t,h=54):
    c=Image.new('RGB',(im.shape[1],im.shape[0]+h),(18,18,18));c.paste(Image.fromarray(im[...,::-1]),(0,h));ImageDraw.Draw(c).text((14,10),t,fill=(240,240,240),font=ImageFont.truetype(F,28) if F else None);return np.array(c)[...,::-1]
sv=lambda n,i:cv2.imwrite(O+n,i,[1,90])
b={'mb0':cv2.imread(S+'pilot/mb0-comp.png'),'mb1':cv2.imread(S+'pbm/mb1-comp.png')}
a={k:cv2.imread(O+k+'.png') for k in b};b={k:cv2.resize(v,(2720,1530)) for k,v in b.items()}
for k in b: sv(f'before-after-{k}.jpg',np.vstack([lab(cv2.resize(b[k],(1600,900),interpolation=3),f'BEFORE - site today ({k.upper()})'),lab(cv2.resize(a[k],(1600,900),interpolation=3),f'AFTER - pilot ({k.upper()})')]))
z=lambda i,x,y,w,h,t:lab(cv2.resize(i[y:y+h,x:x+w],None,fx=2,fy=2,interpolation=3),t)
opt=[cv2.imread(S+f'pbm/fin-mb0-{i}.png') for i in range(4)];o1=[cv2.imread(S+f'pbm/fin-mb1-{i}.png') for i in range(2)]
N=['olive lumbar (default)','rust frayed 45','linen lumbar','jute band 45']
r=[np.hstack([z(opt[i],1080,720,560,300,'MB0 '+N[i]) for i in p]) for p in((0,1),(2,3))]+[np.hstack([z(o1[i],1100,650,560,300,'MB1 '+n) for i,n in((0,N[0]),(1,N[3]))])]
def pair(k,x,y,w,h,t): return np.hstack([z(b[k],x,y,w,h,'before: '+t),z(a[k],x,y,w,h,'after: '+t)])
for q in(('mb0',560,520,560,300,'left sconce'),('mb0',1720,520,560,300,'right sconce'),('mb0',0,680,560,340,'sill vase'),('mb0',2160,1040,560,490,'corner')): r.append(pair(*q))
sv('x2-sheet.jpg',np.vstack(r))
