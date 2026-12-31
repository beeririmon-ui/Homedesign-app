"""4K sheets of four large room crops (2x2) + a board with the seller photos"""
from lib import *
import atlas
from col import CROP,KIND
SZ=(2752,1536)
def boxes(v,ks): return [CROP[v][KIND[k]] for k in ks]
def sheet(v,ks,n):
  C=[(fr(f'cell-{v}-{k}.png'),b) for k,b in zip(ks,boxes(v,ks))];s=np.full((3072,5504,3),255,np.uint8)
  for i,(im,b) in enumerate(C): x,y,w,h=[int(q*2) for q in atlas.pos(i,2,2,SZ)];s[y:y+h,x:x+w]=cv2.resize(im[b[1]:b[3],b[0]:b[2]].clip(0,255).astype(np.uint8),(w,h),interpolation=cv2.INTER_CUBIC)
  wr(n,s);return S+n
def board(items,n):
  T=[]
  for cap,p,b in items:
    i=rd(f'ref/{p}.img');h,w=i.shape[:2]
    if b: i=i[int(b[1]*h):int(b[3]*h),int(b[0]*w):int(b[2]*w)]
    z=min(640/i.shape[1],560/i.shape[0]);i=cv2.resize(i,None,fx=z,fy=z,interpolation=3 if z<1 else 2);q=np.full((620,660,3),255,np.uint8);q[44:44+i.shape[0],10:10+i.shape[1]]=i;cv2.putText(q,cap,(10,32),0,.9,(0,0,0),2);T.append(q)
  T+=[np.full_like(T[0],255)]*(-len(T)%4);wr(n,np.vstack([np.hstack(T[k:k+4]) for k in range(0,len(T),4)]));return S+n
HEAD="Image 1 is a contact sheet of four separate photographs of the same sunlit bedroom, in a 2 x 2 grid with thin white gutters. Image 2 is a board with the seller's photos of the products, only to show what each product looks like. Return image 1 as exactly the same sheet: same grid, same gutters, in each photograph the same camera and framing, the same room, walls, bed, folds and sun patches. Where products were cut out and roughly pasted in, photograph them again for real, standing, hanging or lying in this room, at EXACTLY the same place, outline and size as the pasted ones, never larger, with the seller's shape, pattern, material and colour. They take the light of the room: low warm sun from the window at the left, soft warm shade elsewhere, the same grain and softness as the things beside them, a thin soft contact shadow where they touch, a soft shadow to the right. No cut edges, no halo, nothing floating, nothing extra, no text.\n"
CUSH="It lies there like a real soft cushion: leaning back on the two pillows, its lower edge sunk into the duvet, corners soft and unequal, a small dent and a soft shadow on the pillows behind it; the window-shaped sun patches that lie on the pillows run on across it, sunny part and shaded part, bending over its curve."
if __name__=='__main__': pass
