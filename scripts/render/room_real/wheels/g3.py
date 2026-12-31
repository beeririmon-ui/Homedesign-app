from g2 import *
from g2 import D as D0
from st import G
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
def shade(im,base,x,by,w,h,top,side,right):
  """rough light on a pasted round thing: lit top, dark foot, darker right side; soft shadow on the floor to the right"""
  d=np.abs(im-base).max(2)>4;k=G(np.float32(d),1.5)[...,None];ty=np.clip((yy-(by-h))/h,0,1);tx=np.clip((xx-(x-w/2))/w,0,1)
  f=(top+(side-top)*np.clip((ty-.12)/.45,0,1))*(1-right*tx)*(1-.35*np.clip((ty-.75)/.25,0,1));p=G(im,1.6)*np.clip(f,.2,1.3)[...,None]
  s=np.exp(-(((xx-x-w*.16)/(w*.62))**2+((yy-by+h*.05)/(h*.17))**2)**1.5)*.72;c=np.exp(-(((xx-x)/(w*.44))**2+((yy-by+2)/(h*.06))**2))*.5
  return base*(1-np.maximum(s,c)[...,None])*(1-k)+p*k
def floor(v,n):
  b=state(v,['pouf'] if v=='mb0' else ['pouf','rack','basket']);im=b
  if v=='mb1':
    x,by,w,h=(2520,1396,23*7.2*1.12,40*7.2*1.1) if n==1 else (2545,1392,21*7.2,18.5*7.2);b2=col.box(im,'plta' if n==1 else 'plno',x,by,w,h,tone=(.75,.8,.85));im=shade(b2,im,x,by,w,h,.95,.9,.35)
  x,y,s=(2455,1545,7.56) if v=='mb0' else (1821,1412,6.92);w,h=(50*s,37*s) if n==1 else (40*s,29*s);b2=col.box(im,'pokn' if n==1 else 'pora',x,y,w,h,tone=(.72,.8,.88));t=(.85,.5,.15) if v=='mb0' else (1.0,.85,.45);return shade(b2,im,x,y,w,h,*t)
def rows(L): return L
D=dict(
flo2=dict(cells=[(floor('mb0',1),'mb0','F'),(floor('mb0',2),'mb0','F'),(floor('mb1',1),'mb1','F'),(floor('mb1',2),'mb1','F')] if any('flo2' in a for a in sys.argv) else 0,
 board=D0['flo']['board'],
 p="Rough blurred placeholders were painted where new products stand. Draw each product new, sharp and real, at EXACTLY the place, outline and size of its placeholder, never larger, with the seller's shape, weave and colour from image 2, standing heavily on the floor boards: the lower edge flattened on the boards, a narrow dark contact line under it, and a wide soft dark shadow on the boards to its right and in front, as the lamp foot and the bedside table have. The room is in dusky warm shade; only the sun patches are bright.\nPhotograph 1 (top left): the round knitted cotton pouf X, natural cream: its top catches a little light, its front is in deep warm shade as dark as the duvet front beside it; the lower edge is cut by the picture border; the duvet and blanket press against its left side. Photograph 2 (top right): the low round rattan stool Y, honey brown basket weave, flat woven top, no writing; top lit, front in deep warm shade; lower edge cut by the picture border.\nPhotograph 3 (bottom left): the same pouf X in front of the bed: the low sun from the left lies in soft patches on its left side and on the floor in front, the right half is in warm brown shade; at the right in the corner the tall narrow seagrass basket 1 with two rope handles, empty, in shade. Photograph 4 (bottom right): the same stool Y, sun patches on its left side, right half in warm shade; at the right in the corner the small seagrass pot 2, braided above, tan flat band below, empty, in shade. "),
)
def go(a):
  n,i=(a.split(':')+['1'])[:2];q=D[n];s=sheet2([(im_,CROP[v][c]) for im_,v,c in q['cells']],f'in-{n}.png');b=board(q['board'],f'board-{n}.jpg')
  if i!='pre': call(f'{n}-{i}',[s,b],HEAD+q['p']+REAL,size='4K',mx=4096,note='wheels '+n)
if __name__=='__main__':
  for a in sys.argv[1:]: go(a)
