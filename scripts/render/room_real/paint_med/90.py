import sys;sys.path.insert(0,'/home/user/homedesign-app/scripts/render/room_real/collage')
import med
from go import *
a,b=med.C['MB0'],med.C['MB1'];O=R+'assets/renders/room-real-med-master-2027-01-01/';m=cv2.imread(O+'mb1--v2.png');n=cv2.imread(O+'mb0.png')
def line(im,c,P,col):
  for p,q in zip(P,P[1:]): cv2.line(im,tuple(int(v) for v in c.px(p)),tuple(int(v) for v in c.px(q)),col,2)
M,N=m.copy(),n.copy()
for im,c in((M,b),(N,a)):
  for z,col in((.50,(0,0,255)),(.55,(0,255,0)),(.25,(255,0,0))): line(im,c,[[-1.6,17.75,z],[-1.6,19.66,z],[.2,19.66,z],[.2,17.75,z]],col)
  line(im,c,[[-1.46,18.55,.55],[.2,18.55,.55],[.2,19.45,.55],[-1.46,19.45,.55],[-1.46,18.55,.55]],(255,0,255))
  line(im,c,[[-2.3,18.1,.75],[-2.3,18.1,2.2],[-2.3,17.7,2.2],[-2.3,17.7,.75],[-2.3,18.1,.75]],(0,255,255))
cv2.imwrite(S+'v.png',np.vstack([M[150:],N[150:]])[::1,::1]);cv2.imwrite(S+'v3.png',np.hstack([cv2.resize(m[180:800,560:800],(720,1860),interpolation=3),cv2.resize(n[180:940,0:400],(979,1860),interpolation=3)]))
for p in ([-1.6,17.75,.5],[-1.6,19.66,.5],[.2,19.66,.5],[.2,17.75,.5],[-1.6,19.66,.25]): print(p,np.round(a.px(p)),np.round(b.px(p)))
