from p import *
def honey(src,dst,poly):
  i=cv2.imread(S+src);l=cv2.cvtColor(i,cv2.COLOR_BGR2LAB).astype(np.float32);m=np.zeros(i.shape[:2],np.uint8);cv2.fillPoly(m,[np.int32(poly)],255)
  m=m*((l[...,2]>140))  # straw only, not the tiles
  m=cv2.GaussianBlur(cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((9,9))),(0,0),3)/255.
  bl=cv2.GaussianBlur(l,(0,0),22);a=bl[...,1]-128;b=bl[...,2]-128;print('a',a[m>.5].min(),a[m>.5].mean(),'b',b[m>.5].max())
  l[...,1]+=m*(np.clip(a,9.,11.)-a);l[...,2]+=m*(np.clip(b,27.,31.)-b);cv2.imwrite(S+dst,cv2.cvtColor(l.clip(0,255).astype(np.uint8),cv2.COLOR_LAB2BGR))
k=1.0686
FP=[(x*k,y*k) for x,y in[(1540,1060+0),(2160,1060),(2260,2500),(1440,2860),(1440,2400)]]
if __name__=='__main__':
  B=[600,990,1120,1282]
  honey('M0B-plants-v2-1.png','b1c.png',[(1540*k,640*k),(2165*k,640*k),(2260*k,1050*k),(2200*k,1420*k),(1480*k,1420*k),(1440*k,1050*k)])
  back('cur11.png',B,'b1c.png','tb2.png',[[(700,1045),(1078,1045),(1078,1276),(700,1276)]],f=10)
  f=cv2.imread(S+'tb2.png').astype(np.float32)
  # wall behind the front basket: one soft tone instead of the hard rectangle
  w=np.zeros(f.shape[:2],np.uint8);cv2.fillPoly(w,[np.int32([(1037,1085),(1074,1085),(1074,1176),(1046,1172),(1040,1140)])],255)
  tone=f[1092:1108,1076:1084].reshape(-1,3).mean(0) if 1 else 0;a=cv2.GaussianBlur(w,(0,0),3)[...,None]/255.
  f=f*(1-a)+(tone*.97)*a;cv2.imwrite(S+'tb2.png',f.clip(0,255).astype(np.uint8));see('tb2.png',(620,980,1130,1300),w=1530)
  f=cv2.imread(S+'tb2.png').astype(np.float32)
  l=cv2.cvtColor(f.astype(np.uint8),cv2.COLOR_BGR2LAB);straw=((l[...,2]>142)|(f.mean(2)<95)).astype(np.uint8);z=np.zeros_like(straw)
  cv2.fillPoly(z,[np.int32([(752,1060),(905,1064),(910,1170),(897,1210),(905,1250),(880,1262),(780,1262),(760,1210),(752,1180)])],1);cv2.fillPoly(z,[np.int32([(912,1086),(1018,1086),(1040,1130),(1055,1200),(1050,1265),(1000,1278),(920,1275),(890,1215),(902,1170)])],1)
  straw=cv2.morphologyEx(straw*z,cv2.MORPH_CLOSE,np.ones((7,7)))
  def fill(P,t,sg=5):
    global f
    w=np.zeros(f.shape[:2],np.uint8);cv2.fillPoly(w,[np.int32(P)],255);a=cv2.GaussianBlur(w,(0,0),sg)/255.*(1-cv2.GaussianBlur(cv2.dilate(straw,np.ones((3,3))).astype(np.float32),(0,0),.8));a=a[...,None];f=f*(1-a)+t*a
  wr=np.array(f[1078:1086,1064:1076].reshape(-1,3).mean(0));fill([(1000,1100),(1078,1094),(1078,1180),(1045,1178),(885,1168),(890,1110),(960,1104)],wr*.93)
  wl=np.array(f[1120:1160,712:726].reshape(-1,3).mean(0));fill([(735,1100),(775,1095),(770,1170),(738,1180)],wl*.95)
  sk=np.array(f[1205:1225,735:745].reshape(-1,3).mean(0));fill([(746,1196),(764,1192),(770,1222),(750,1232)],sk,3)
  cv2.imwrite(S+'tb2.png',f.clip(0,255).astype(np.uint8));see('tb2.png',(620,980,1130,1300),w=1100)
  p='Edit image 1, a detail of a photograph of a room corner with two seagrass belly baskets. The baskets are right: keep them exactly as they are, same place, same outline, same size, same weave, same open mouths, same handles, same plant stems; only give the right third of both a soft warm brown shade, as the sun comes from the left; the straw is honey coloured everywhere, never green or lemon yellow. The wall, the skirting and the floor around them are badly retouched: photograph these again for real. The plaster is smooth even light beige; the stone skirting runs whole and straight behind both baskets along both walls into the corner; the patterned tiles are whole. The soft shadow of the plant stems stays on the right wall. Each basket throws ONE soft wide shadow with blurred edges to the right, over the tiles and low on the skirting and wall, darkest only in the thin gap under the basket. No black line, no square or hard-edged patch of shadow on the wall, no dark smudge left of the rear basket, no orange or brown specks, no old outlines.'
  p+=' Everything else stays exactly as it is, same camera, same framing. One real photograph, sharp, nothing added, no text.'
  import os
  if not os.path.exists(S+'M0B-plants-v2-2.png'): item('M0B-plants','tb2.png','v2-2',p,box=B,refs=[S+'ref-baskets.jpg'])
