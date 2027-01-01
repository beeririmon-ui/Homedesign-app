"""MB0 collage of the Mediterranean master, computed from the painted MB1 v2. $0. -> collage71/med0/base-MB0.png
Uses med.py/lib.py of scripts/render/room_real/collage as they are; what changes for a painted MB1 is here."""
import sys,os
sys.path.insert(0,'/home/user/homedesign-app/scripts/render/room_real/collage')
import lib,med,cv2,numpy as np,json
from lib import *
PM=S+'paint-med/';OUT=S+'med0/';os.makedirs(OUT,exist_ok=True)
F1=cv2.imread(R+'assets/renders/room-real-med-master-2027-01-01/mb1--v2.png');F=cv2.imread(med.F0+'--v2.png');a,b=med.C['MB0'],med.C['MB1']
pc=lambda k:(lambda q:(q[...,:3],q[...,3]/255.))(cv2.imread(PM+f'pcut/{k}.png',-1))
# 1. MB1 without products: the empty collage in the painted tone, over every product AND its painted shadow on the wall (60-90 px to the right)
E1=cv2.imread(S+'empty/MB1.png');M=json.load(open(R+'assets/renders/room-real-med-master-2027-01-01/manifest.json'))['frames']['mb1']['products'];d=np.zeros((H,W),np.float32)
for p in M:
    if p['slot'] in ('pillowcases','cushions','throw','curtains','sill-vase'): continue
    x0,y0,x1,y1=p['box'];l,r,t,bt=(45,75,40,30) if 'sconce' in p['slot'] else (25,105,22,14);d[max(0,y0-t):y1+bt,max(0,x0-l):x1+r]=1
E1=mix(F1,toned(F1,E1,d),cv2.GaussianBlur(d,(0,0),9));cv2.imwrite(OUT+'E1.png',E1)
bare0=med.bare
def bare(Fx,E):
    """as med.bare, but the headboard over the pillows, with the sun on it, stays as painted"""
    B=bare0(Fx,E);q=poly([(1098,655),(1738,658),(1738,735),(1712,736),(1690,742),(1560,748),(1500,738),(1420,722),(1398,715),(1392,708),(1320,722),(1250,728),(1180,722),(1140,706),(1120,708),(1098,760)],3);return mix(B,F1,q)
med.bare=bare
e=med.e0(E1,F1,F,False);cv2.imwrite(OUT+'e0.png',e);cv2.imwrite(PM+'v2.jpg',np.vstack([E1,e])[::2,::2],[1,92])
# 2. MB0 room repairs: dark iron rod and no beam as in MB1, clean right edge, tables with the front of MB1 (no knob)
wl=flat(F1[180:380,1100:1700],30)
L=cv2.cvtColor(e,6).astype(np.float32);wz=poly([(225,0),(556,0),(556,420),(400,420),(392,210),(340,110)]);dk=(wz>0)&(L<150)&(np.ptp(e.astype(int),2)<45);k=cv2.GaussianBlur(cv2.morphologyEx(dk.astype(np.uint8),cv2.MORPH_OPEN,np.ones((9,9))).astype(np.float32),(0,0),4)
e=np.clip(e*(1+.42*k[...,None]),0,255).astype(np.uint8);bm=(poly([(470,0),(566,0),(566,70),(540,70),(505,45)])*255).astype(np.uint8);e=cv2.inpaint(e,bm,7,cv2.INPAINT_TELEA);e=mix(e,cv2.GaussianBlur(e,(0,0),7),cv2.GaussianBlur(bm,(0,0),3).astype(np.float32)/255)
rod=np.zeros((H,W),np.uint8);cv2.line(rod,(355,-6),(541,117),255,9,cv2.LINE_AA);cv2.circle(rod,(541,117),8,255,-1);rm=cv2.GaussianBlur(rod,(0,0),.8).astype(np.float32)/255;e=mix(e,np.full_like(e,(34,38,48)),rm)
e=heal(e,rect(2430,940,W-3,1255),wl)
bed=poly(med.BED0,1.5)
def face(x0,flip):
    global e
    n=np.float32([[0,0],[450,0],[450,540],[0,540]]);q=b.px(np.array([[.25,18.06,.54],[.70,18.06,.54],[.70,18.06,0],[.25,18.06,0]]));f=cv2.warpPerspective(F1,cv2.getPerspectiveTransform(np.float32(q),n),(450,540));al=np.zeros((540,450),np.uint8);cv2.rectangle(al,(28,0),(421,539),255,-1);cv2.rectangle(al,(0,28),(449,539),255,-1);cv2.circle(al,(28,28),28,255,-1);cv2.circle(al,(421,28),28,255,-1);al=al/255.
    l=[];i=lay(e,(f[:,::-1] if flip else f,al.astype(np.float32)),a.px(np.array([[x0,18.06,.545],[x0+.45,18.06,.545],[x0+.45,18.06,0],[x0,18.06,0]])),log=l);e=mix(i,e,bed)
face(.25,False);face(-2.10,True)
# 3. linen: no old sun slits, no old fringe; then the pillows without the large old cushion
lin=flat(F[1330:1500,860:1450],18);lin=(lin*.55+lin.reshape(-1,3).mean(0)*.45).astype(np.uint8);e=heal(e,[(880,1225),(1560,1225),(1560,1350),(880,1350)],lin);e=heal(e,[(500,1290),(540,1245),(700,1170),(760,1180),(600,1330),(520,1345)],lin)
cl=med.cloths();A=med.items('MB0',F,cl);o=e.copy()
li=cv2.cvtColor(o,cv2.COLOR_BGR2LAB).astype(np.float32);cm=poly(med.CUSH0,0,9)
for P_,x in ((med.PIL0[0],1190),(med.PIL0[1],1600)):   # the cloth of each pillow runs on where the old cushion lay
    q=poly([P_])*np.clip(cv2.GaussianBlur(cv2.dilate(cm,np.ones((15,15))),(0,0),8)*1.15,0,1);pt=flat(o[800:930,x-120:x] if x<1400 else o[800:930,x:x+120],20);sh=np.median(o[790:850,1090:1170].reshape(-1,3),0) if x<1400 else np.median(o[790:850,1620:1720].reshape(-1,3),0);t=np.tile(pt,(14,24,1))[:H,:W].astype(np.float32);t=t/pt.reshape(-1,3).mean(0)*sh;o=mix(o,np.clip(t,0,255),cv2.GaussianBlur(q,(0,0),1))
o=mix(o,np.full_like(o,(30,38,56)),cv2.GaussianBlur(cm*(1-np.maximum(poly(med.PIL0),poly([(1150,945),(1560,945),(1560,1010),(1150,1010)])))*poly([(1180,770),(1560,770),(1560,945),(1180,945)]),(0,0),1))
o=mix(o,np.full_like(o,o[1000:1010,1000:1120].reshape(-1,3).mean(0)),cv2.GaussianBlur(cm*poly([(1100,944),(1600,944),(1600,1010),(1100,1010)]),(0,0),2))
pm=poly(med.PIL0,1.2)
LOG={}
def put(name,fn,sh=0,con=.3):
    """sh: metres to the right where the soft shadow falls on the wall behind, as painted in MB1"""
    global o
    l=[];n=fn(o,l);al=np.max(l,0);LOG[name]=al
    if sh: s=cv2.GaussianBlur(cv2.warpAffine(al,np.float32([[1,0,sh[0]],[0,1,sh[1]]]),(W,H)),(0,0),sh[2])*(1-al)*(1-bed);n=(n*(1-.24*s[...,None])).astype(np.uint8)
    o=contact(n,[al],con) if con else n
first=lambda s:A[s][next(iter(A[s]))]
# curtain: the painted one, rod to where the bed hid it
cs=crop_=cv2.imread(PM+'window-1.png');k=2048/870.;q=np.float32([(770,114),(871,142),(884,800),(757,836)]);src=np.float32([((x-190)*k,(y-50)*k) for x,y in q]);tx=cv2.warpPerspective(cs,cv2.getPerspectiveTransform(src,np.float32([[0,0],[300,0],[300,1700],[0,1700]])),(300,1700),flags=cv2.INTER_AREA)
TB=poly([med.TABL,rect(511,1020,784,1345)],1)
def crt(i,l): n=[];z=paste(i,tx[:,::-1],np.ones(tx.shape[:2],np.float32),cv2.getPerspectiveTransform(np.float32([[0,0],[300,0],[300,1700],[0,1700]]),np.float32([(404,31),(546,121),(567,1150),(372,1256)])),(1,1,1),n);l.append(n[0]*(1-TB));return mix(z,i,TB)
put('curtains',crt,con=0);o=mix(o,np.full_like(o,(34,38,48)),rm)
put('bedside-sconces',first('bedside-sconces'),con=0)
put('sill-vase',lambda i,l:stand(i,a,pc('sill1'),[-2.42,18.35,.75],h=.28,log=l))
W1=(84,8,9)
put('shelf-vase-left',lambda i,l:stand(i,a,pc('shelfL'),[-.86,17.76,1.10],h=.29,log=l),W1)
put('shelf-vase-right',lambda i,l:stand(i,a,pc('amphS'),[-.07,17.76,1.10],h=.26,log=l),W1)
put('left-table',lambda i,l:stand(i,a,pc('group'),[-1.875,17.90,.545],w=.30,log=l),(98,14,11))
put('bedside-carafe',lambda i,l:stand(stand(i,a,pc('jug'),[.42,17.80,.55],h=.24,log=l),a,pc('jar'),[.57,17.82,.55],h=.15,log=l),(70,8,9))
put('candle-holders',first('candle-holders'))
put('pillowcases',lambda i,l:(l.append(pm),med.light(dye(i,pm,cl['caramel'],.85),apply(plane_H(b,a,'y',17.88),np.float32([(1150,742),(1236,756),(1208,800),(1138,835)])),(1.18,1.24,1.3),7))[1],con=0)
c_,al_=pc('cushion');hh,ww=al_.shape
sc=.50*535/ (937*.80);CX=1385  # top edge 50 cm at the pillow's depth
def cus(i,l): u=CX-ww*sc*.5;v=992-hh*sc;return paste(i,c_,al_,np.float32([[sc,0,u],[0,sc,v],[0,0,1]]),(1,1,1),l)
put('cushions',cus,con=.42)
# towel: the painted one, taken flat off the bed of MB1 and laid on the bed of MB0
T=cv2.imread(PM+'towel-1.png');kk=2752/1200.;hz=lambda P_:np.float32([((x-400)*kk,(y-800)*kk) for x,y in P_]);rc=lambda P_,w,h:cv2.warpPerspective(T,cv2.getPerspectiveTransform(hz(P_),np.float32([[0,0],[w,0],[w,h],[0,h]])),(w,h),flags=cv2.INTER_CUBIC)
body=rc([(872,893),(1533,974),(1192,1108),(462,949)],1640,900).astype(np.float32);fr=rc([(1533,974),(1580,1080),(1243,1232),(1192,1108)],90,900).astype(np.float32)
# seen from the foot of the bed the stripes run straight away from the viewer: the SKU's own stripes, in the colour and the fold shading of the painted towel
st=cv2.resize(med.towel()[:,80:-80],(1640,900),interpolation=cv2.INTER_AREA).astype(np.float32);z=lambda i:cv2.cvtColor(i.clip(0,255).astype(np.uint8),cv2.COLOR_BGR2LAB).reshape(-1,3).astype(np.float32);sb,ss=z(body[60:840]),z(st);hi=lambda q:q[:,1]>np.percentile(q[:,1],75);lo=lambda q:q[:,1]<np.percentile(q[:,1],25)
r0,c0=np.median(body[60:840].reshape(-1,3)[hi(sb)],0),np.median(body[60:840].reshape(-1,3)[lo(sb)],0);r1,c1=np.median(st.reshape(-1,3)[hi(ss)],0),np.median(st.reshape(-1,3)[lo(ss)],0);st=c0+(st-c1)*((c0-r0)/np.where(np.abs(c1-r1)<4,4,c1-r1))
Lb=cv2.cvtColor(body.astype(np.uint8),6).astype(np.float32);fo=cv2.GaussianBlur(Lb,(0,0),sigmaX=60,sigmaY=16);fo=fo/cv2.GaussianBlur(fo,(0,0),150);st*=np.clip(1+(fo-1)*.75,.8,1.15)[...,None]
tw=np.hstack([fr[:,::-1],st,fr]).clip(0,255).astype(np.uint8)
on=poly(med.BED0,1.5,9)
def thr(i,l): n=[];z=med.band(i,a,tw,-1.61,.21,18.55,19.45,n,tone=(1,1,1),z=.60);yy=1031+np.float32(8*np.sin(np.arange(W)/210.)+5*np.sin(np.arange(W)/83.+1));y2=1251-np.float32(7*np.sin(np.arange(W)/260.+.5)+5*np.sin(np.arange(W)/97.)+6);Y=np.arange(H,dtype=np.float32)[:,None];wv=np.clip(Y-yy[None],0,1)*np.clip(y2[None]-Y,0,1);l.append(np.max(n,0)*on*wv);return mix(i,z,on*np.float32(wv)*(np.max(n,0)>.3))
put('throw',thr)
bh=lambda fn:(lambda i,l:(lambda n,z:(l.append(np.max(n,0)*(1-bed)),mix(z,i,bed))[1])(*(lambda n:(n,fn(i,n)))([])))
put('fixed-lamp',first('fixed-lamp'));put('fixed-tree',first('fixed-tree'))
put('magazine-holder',bh(lambda i,l:stand(i,a,pc('mag'),[1.22,18.20,0],h=.47,log=l)))
cv2.imwrite(OUT+'base-MB0.png',o)
BX={k:[int(v) for v in (np.where(m.max(0)>.5)[0][0],np.where(m.max(1)>.5)[0][0],np.where(m.max(0)>.5)[0][-1]+1,np.where(m.max(1)>.5)[0][-1]+1)] for k,m in LOG.items()};json.dump(BX,open(OUT+'boxes.json','w'),indent=1);print(BX)
cv2.imwrite(PM+'v2.jpg',o,[1,92])
np.savez_compressed(PM+'mb0-masks.npz',bed=(bed*255).astype(np.uint8),**{k.replace('-','_'):(m*255).astype(np.uint8) for k,m in LOG.items()})
