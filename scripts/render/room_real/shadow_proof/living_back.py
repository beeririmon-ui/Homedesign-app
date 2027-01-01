"""Boho living, the sconce take back into the cleaned frame (same return as back.py: ECC, far-field tone match, take used within 95 px of each lamp); lamps keep the pixels of m0-b--v2."""
from sp import *
import back
OL=R+'assets/renders/room-real-boho-living-2027-01-01/';SL=C71+'paint-living/shadow/';M=dict(np.load(SL+'masks.npz'));a=cv2.imread(OL+'m0-b--v2.png');b=cv2.imread(SL+'clean.png').astype(np.float32)
back.NEAR['sconces']=dict(left=95,right=95);back.back(b,'sconces',SL+'sconces-r2-1.png',M);prod=cv2.erode(M['left']|M['right'],np.ones((3,3),np.uint8))
pm=cv2.GaussianBlur(prod,(0,0),.7).astype(np.float32)[...,None]/255;b=b*(1-pm)+a*pm;o=b.clip(0,255).astype(np.uint8);o[prod>127]=a[prod>127];cv2.imwrite(SL+'take.png',o)
q=[1150,440,2300,740];cv2.imwrite(SL+'x-take.jpg',np.vstack([a[q[1]:q[3],q[0]:q[2]],cv2.imread(SL+'clean.png')[q[1]:q[3],q[0]:q[2]],o[q[1]:q[3],q[0]:q[2]]]),[1,90])
